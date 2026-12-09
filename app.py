"""FactoryIQ local demonstration. Run: streamlit run app.py."""
import hashlib
from datetime import timedelta
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from src.database import load_database
from src.analytics import calculate_kpis, filter_data, group_metrics, defect_summary, daily_metrics
from src.insights import Thresholds, generate_insights
from src.assistant import EXAMPLES, answer_question
from src.roi import calculate_roi
from src.llm import llm_available, classify_question

st.set_page_config(page_title="FactoryIQ · Manufacturing intelligence", page_icon="🏭", layout="wide")
st.markdown("""<style>
.block-container {padding-top:4rem; padding-bottom:3rem; max-width:1600px}
h1 {letter-spacing:-1.5px} h2,h3 {letter-spacing:-.5px}
[data-testid="stMetric"] {background:white; border:1px solid #e1e7ef; border-radius:12px; padding:16px}
[data-testid="stMetricLabel"] {color:#53677c}
[data-testid="stMetricValue"] {font-size:1.75rem}
[data-testid="stSidebar"] {border-right:1px solid #e1e7ef}
.eyebrow {color:#087f8c; font-size:12px; letter-spacing:2px; font-weight:700}
.hero-sub {color:#53677c; font-size:17px; margin-bottom:24px}
.synthetic {display:inline-block;background:#dff3ed;color:#11634c;border-radius:12px;padding:8px 12px;font-size:11px;font-weight:700}
</style>""", unsafe_allow_html=True)
COLORS = ["#087f8c", "#e59b38", "#5c6bc0", "#dc6571", "#58a898", "#8097ab"]


@st.cache_data
def get_data():
    return load_database()


def chart(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=12, r=12, t=25, b=12),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Arial", color="#334b63"),
                      colorway=COLORS, legend=dict(orientation="h", y=1.15),
                      hoverlabel=dict(bgcolor="white"))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#e4eaf1", zeroline=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def percent(value):
    return "N/A" if value is None or pd.isna(value) else f"{value:.2%}"


def show_insight(item):
    with st.container(border=True):
        st.markdown(f"**{item['title']}**")
        st.write(item["evidence"])
        st.caption("Next step · " + item["action"])


production, all_defects = get_data()
minimum, maximum = production.timestamp.min().date(), production.timestamp.max().date()
with st.sidebar:
    st.markdown("### ▦ FactoryIQ")
    st.caption("MANUFACTURING INTELLIGENCE")
    st.divider()
    st.markdown("**Reporting scope**")
    selected_dates = st.date_input("Date range", (minimum, maximum), min_value=minimum, max_value=maximum)
    areas = st.multiselect("Manufacturing area", sorted(production.area.unique()))
    line_options = production[production.area.isin(areas)] if areas else production
    lines = st.multiselect("Production line", sorted(line_options.line.unique()))
    equipment_options = line_options[line_options.line.isin(lines)] if lines else line_options
    equipment = st.multiselect("Equipment", sorted(equipment_options.equipment.unique()))
    shifts = st.multiselect("Shift", ["Shift 1", "Shift 2", "Shift 3"])
    categories = st.multiselect("Defect category", sorted(all_defects.defect_category.unique()))
    st.caption("Empty selections include all. Defect category narrows attribution charts and priorities; production KPIs retain all defects.")
    with st.expander("Screening thresholds"):
        target = st.slider("FPY target (%)", 85., 99., 95., .5)
        sample = st.number_input("Minimum inspected units", 100, 100000, 1000, 100)
        increase = st.slider("Defect increase threshold (pp)", .5, 5., 1.5, .5)
        window = st.selectbox("Comparison window (days)", [14, 7, 21, 28])
        st.caption("At least 7 production days per window. Yield change screen: 1 pp. Equipment scrap screen: ≥1.5× peers and ≥0.5 pp higher.")
    st.divider()
    st.markdown("🟢 **Synthetic data only**")
    st.caption("90 days · 8 areas · 16 inspection systems\n\nFixed seed 42 · No company records")

if len(selected_dates) != 2:
    st.info("Select an end date to complete the reporting period.")
    st.stop()
start, end = selected_dates
selected, attributed = filter_data(production, all_defects, start, end,
    categories=categories or None, area=areas or None, line=lines or None,
    equipment=equipment or None, shift=shifts or None)
kpi = calculate_kpis(selected)
config = Thresholds(min_units=int(sample), target_fpy=target / 100,
                    defect_increase_pp=increase, window_days=window)
insights = generate_insights(selected, attributed, config)
period = f"{start:%b %d, %Y} – {end:%b %d, %Y}"
st.markdown('<div class="eyebrow">OPERATIONS / QUALITY </div>', unsafe_allow_html=True)
left, right = st.columns([4, 1])
with left:
    st.title("FactoryIQ")
    st.markdown('<div class="hero-sub"></div>', unsafe_allow_html=True)
with right:
    st.markdown('<span class="synthetic">SYNTHETIC DEMONSTRATION</span>', unsafe_allow_html=True)
    st.caption("Local analytics")
st.caption(f"{period}  •  {len(selected):,} production batches  •  {selected.area.nunique()} areas  •  {selected.equipment.nunique()} inspection systems")
if selected.empty:
    st.warning("No production matches this selection. Reset filters or broaden the period.")

overview, signals, assistant, value, methods = st.tabs(["Performance", "Investigation queue", "Ask FactoryIQ", "Business value", "Methods"])

with overview:
    for cols, metrics in [
        (st.columns(4), [("Units inspected", f"{kpi['units_inspected']:,.0f}"), ("First-pass yield", percent(kpi["fpy"])),
                         ("Scrap rate", percent(kpi["scrap_rate"])), ("Rework rate", percent(kpi["rework_rate"]))]),
        (st.columns(4), [("Scrap cost", f"${kpi['scrap_cost']:,.0f}"), ("Rework cost", f"${kpi['rework_cost']:,.0f}"),
                         ("Downtime · equipment hours", f"{kpi['downtime_hours']:,.1f}"), ("Defective units", f"{kpi['reworked_units'] + kpi['scrapped_units']:,.0f}")])]:
        for column, (label, number) in zip(cols, metrics):
            column.metric(label, number)
    st.caption("Rates use inspected units across the operational selection. Rework and scrap are mutually exclusive. Downtime sums equipment hours, not plant elapsed time.")
    if not selected.empty:
        daily = daily_metrics(selected)
        st.subheader("Production & first-pass yield")
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(x=daily.date, y=daily.units_inspected, name="Inspected units", marker_color="#d4e9ec"), secondary_y=False)
        fig.add_trace(go.Scatter(x=daily.date, y=daily.fpy, name="Daily FPY", line=dict(color="#a1b0c0", width=1)), secondary_y=True)
        fig.add_trace(go.Scatter(x=daily.date, y=daily.rolling_fpy, name="7-day weighted FPY", line=dict(color=COLORS[0], width=3)), secondary_y=True)
        fig.update_yaxes(title_text="Inspected units", secondary_y=False)
        fig.update_yaxes(title_text="First-pass yield", tickformat=".1%", secondary_y=True)
        chart(fig)
        a, b = st.columns(2)
        with a:
            st.subheader("Defect Pareto")
            pareto = defect_summary(attributed)
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_trace(go.Bar(x=pareto.defect_category, y=pareto.defective_units, name="Primary defective units", marker_color=COLORS[0]))
            fig.add_trace(go.Scatter(x=pareto.defect_category, y=pareto.cumulative_pct, name="Cumulative %", line=dict(color=COLORS[1])), secondary_y=True)
            fig.update_yaxes(range=[0, 105], ticksuffix="%", secondary_y=True)
            chart(fig, 390)
        with b:
            st.subheader("Yield by manufacturing area")
            by_area = group_metrics(selected, "area").sort_values("fpy")
            fig = px.bar(by_area, x="fpy", y="area", orientation="h", text=by_area.fpy.map(lambda x: f"{x:.1%}"), color_discrete_sequence=[COLORS[0]], labels={"fpy": "First-pass yield", "area": ""})
            fig.add_vline(x=target / 100, line_dash="dot", line_color=COLORS[1])
            fig.update_xaxes(tickformat=".0%", range=[0, 1.03])
            chart(fig, 390)
        a, b = st.columns(2)
        with a:
            st.subheader("Defects by equipment")
            attribution = attributed.merge(selected[["batch_id", "equipment"]], on="batch_id", validate="many_to_one")
            equipment_defects = attribution.groupby("equipment")[["reworked_units", "scrapped_units"]].sum().reset_index()
            equipment_defects = equipment_defects.rename(columns={"reworked_units": "Rework", "scrapped_units": "Scrap"}).melt(id_vars="equipment", var_name="Disposition", value_name="Units")
            chart(px.bar(equipment_defects, x="equipment", y="Units", color="Disposition", color_discrete_sequence=COLORS, labels={"equipment": ""}), 350)
        with b:
            st.subheader("Shift performance")
            by_shift = group_metrics(selected, "shift")
            shift_rates = by_shift.melt(id_vars="shift", value_vars=["scrap_rate", "rework_rate"], var_name="Disposition", value_name="Rate")
            shift_rates["Disposition"] = shift_rates.Disposition.map({"scrap_rate": "Scrap", "rework_rate": "Rework"})
            fig = px.bar(shift_rates, x="shift", y="Rate", color="Disposition", color_discrete_sequence=[COLORS[1], COLORS[0]], labels={"shift": ""})
            fig.update_yaxes(tickformat=".1%")
            chart(fig, 350)
        st.caption("Pareto and equipment counts honor defect categories. Area and shift rates include all primary defects. Rate comparisons may reflect product mix.")
    with st.expander("Review or export the selected production records"):
        st.dataframe(selected, hide_index=True, width="stretch")
        st.download_button("Download synthetic production CSV", selected.to_csv(index=False), "factoryiq_production.csv", "text/csv")
        st.download_button("Download selected defect attribution CSV", attributed.to_csv(index=False), "factoryiq_defects.csv", "text/csv")

with signals:
    st.subheader("Where to investigate next")
    st.write("Transparent screening rules turn verified metrics into an engineering review queue.")
    st.info("These signals are observed associations. They are neither verified root causes nor trained machine-learning predictions. Threshold crossings are not statistical significance tests.")
    ordered = sorted(insights, key=lambda x: {"priority": 0, "equipment": 1, "trend": 2, "improvement": 3, "area": 4, "insufficient": 5}.get(x["kind"], 6))
    if not ordered:
        st.info("No signals crossed the configured thresholds. This does not establish process stability.")
    for index, item in enumerate(ordered):
        show_insight(item)
    st.markdown("#### Illustrative opportunity")
    st.write(f"A hypothetical 20% reduction in the selected scrap baseline would avoid **${kpi['scrap_cost'] * .2:,.0f}** over this period, before project costs. Validate the reduction through a controlled pilot.")

with assistant:
    st.subheader("Ask your manufacturing data")
    use_llm = False
    if llm_available():
        use_llm = st.toggle("Use external LLM to classify questions", value=False,
                            help="Sends question text only to OpenAI. Do not enter company-sensitive information. Metrics remain local.")
    if use_llm:
        st.caption("ACTIVE MODE: LLM INTENT CLASSIFICATION · Questions go to OpenAI; all numbers and answer text are produced locally. Requests may incur API costs.")
    else:
        st.caption("ACTIVE MODE: OFFLINE · Deterministic intent matching and response templates. No generative model or external API is used.")
    st.write("Answers use the current production selection. Defect-category filters affect top defects and cost priorities only.")
    scope = hashlib.sha256(repr((start, end, areas, lines, equipment, shifts, categories, config, use_llm)).encode()).hexdigest()
    if st.session_state.get("chat_scope") != scope:
        st.session_state.chat_scope = scope
        st.session_state.messages = []
    example = st.selectbox("Try a verified question", EXAMPLES)
    example_clicked = st.button("Ask selected question", type="primary")
    history = st.container()
    question = st.chat_input("Ask about scrap, yield, defects, equipment, trends or savings")
    if example_clicked:
        question = example
    if question:
        intent, mode = (None, "Offline · deterministic templates")
        if use_llm:
            with st.spinner("Classifying question…"):
                intent, mode = classify_question(question)
        response = f"*{mode}*\n\n" + answer_question(question, selected, attributed, config, period, intent)
        st.session_state.messages.extend([{"role": "user", "content": question}, {"role": "assistant", "content": response}])
    with history:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    st.caption("Conversation resets when the reporting scope or thresholds change, so old answers cannot be mistaken for current results.")

with value:
    st.subheader("Make the business case")
    st.write("Measured synthetic costs establish the baseline. Improvement rates and time savings are hypothetical inputs.")
    days = (end - start).days + 1
    st.info(f"Baseline: ${kpi['scrap_cost']:,.2f} scrap + ${kpi['rework_cost']:,.2f} rework over {days} selected calendar days. Categories do not restrict this baseline.")
    a, b, c = st.columns(3)
    with a:
        scrap_reduction = st.slider("Expected scrap reduction (%)", 0, 100, 20)
        rework_reduction = st.slider("Expected rework reduction (%)", 0, 100, 15)
    with b:
        hours = st.number_input("Engineering hours saved / month", min_value=0., value=8., step=1.)
        wage = st.number_input("Hourly labor cost ($)", min_value=0., value=65., step=5.)
    with c:
        implementation = st.number_input("Implementation cost ($)", min_value=0., value=12000., step=1000.)
        operating = st.number_input("Annual operating cost ($)", min_value=0., value=2400., step=100.)
    if kpi["units_inspected"] > 0:
        roi = calculate_roi(kpi["scrap_cost"], kpi["rework_cost"], days, scrap_reduction / 100,
                            rework_reduction / 100, hours, wage, implementation, operating)
        a, b, c = st.columns(3)
        a.metric("Monthly gross value", f"${roi['monthly_savings']:,.0f}")
        b.metric("Annual gross value", f"${roi['annual_savings']:,.0f}")
        c.metric("Annual net value", f"${roi['annual_net_savings']:,.0f}")
        a, b = st.columns(2)
        a.metric("Payback", "Not reached" if roi["payback_months"] is None else f"{roi['payback_months']:.1f} months")
        b.metric("First-year ROI", "N/A · no implementation cost" if roi["first_year_roi"] is None else f"{roi['first_year_roi']:.1%}")
        breakdown = pd.DataFrame({"Benefit": ["Avoided scrap", "Avoided rework", "Engineering capacity"], "Annual value ($)": [roi["annual_scrap_savings"], roi["annual_rework_savings"], roi["annual_engineering_capacity_value"]]})
        chart(px.bar(breakdown, x="Annual value ($)", y="Benefit", orientation="h", color="Benefit", color_discrete_sequence=COLORS), 230)
    else:
        st.warning("ROI projections are unavailable without an inspected-production baseline.")
    st.caption("Engineering hours cover reporting/analysis only; exclude rework labor already captured in rework cost. Capacity value is not cash savings unless spending is actually avoided. No downtime, throughput or yield savings are added again.")
    with st.expander("ROI formulas & assumptions"):
        st.markdown("""- Annualized baseline = selected cost ÷ selected calendar days × 365.
- Annual gross value = annualized scrap × scrap reduction + annualized rework × rework reduction + monthly engineering hours × hourly labor cost × 12.
- Monthly gross value = annual gross ÷ 12.
- Annual net value = annual gross − annual operating cost (before one-time implementation).
- Payback months = implementation cost ÷ (annual net ÷ 12), only when annual net is positive.
- First-year ROI = (annual net − implementation cost) ÷ implementation cost; undefined if implementation cost is zero.

Assumes the selected production rate, cost mix and benefits persist for a full year, with immediate full adoption. Excludes ramp-up, discounting and tax effects. This is a scenario estimate, not a financial forecast.""")

with methods:
    st.subheader("Transparent by design")
    st.markdown("""**Data grain:** one production batch per inspection system, shift and calendar day. A separate fact table assigns each rejected unit exactly one primary defect and final disposition.

| KPI | Formula / denominator |
|---|---|
| First-pass yield | First-pass accepted ÷ inspected units |
| Scrap rate | Scrapped units ÷ inspected units |
| Rework rate | Reworked units ÷ inspected units |
| Defect rate | (Reworked + scrapped) ÷ inspected units |
| Scrap cost | Sum of scrapped units × unit scrap cost |
| Rework cost | Sum of reworked units × unit rework cost |
| Quality cost | Scrap cost + rework cost |
| Downtime | Sum of equipment downtime minutes ÷ 60 |
| 7-day FPY | Sum of accepted ÷ sum of inspected over a trailing 7-calendar-day window |

All rates aggregate counts before division. Zero inspected units produce N/A, not a misleading 0%. Reworked units are recovered units, separate from scrap; final yield is not first-pass yield. This prototype does not calculate OEE.

**Filter scope:** dates, areas, lines, equipment and shifts constrain all production and defect records. Categories constrain defect attribution only. Filtering production to defective units would bias FPY, so accepted-unit denominators are preserved.

**Screening limitations:** configurable minimum unit counts and window thresholds. No trained model, causal inference or formal statistical significance test. Equipment and line are paired in this synthetic dataset; their effects cannot be separated. Product mix and sample size matter.

**Deployment boundary:** synthetic local demonstration only. Not production validated, enterprise ready or represented as ITAR compliant. Real deployment needs security, IT, legal, export-control and operational approvals. Use approved tools and classified-data handling policies; keep human ownership of process decisions.

**Scenario guide:** L03 deteriorates; EQ-11 has elevated scrap; Shift 3 in Alignment has a quality issue; site FPY gradually declines; Coating improves following a simulated intervention on October 24, 2026. These are deliberately injected patterns, not discovered real events.
""")
    st.caption("Project documentation contains the architecture, validation record, demo script, deployment roadmap and interview preparation materials.")
