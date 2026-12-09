"""Offline intent matching; every answer renders trusted calculated metrics."""
import re
from src.analytics import calculate_kpis, group_metrics, defect_summary
from src.insights import generate_insights, Thresholds

EXAMPLES = [
    "Which production line has the highest scrap rate?",
    "What are our top three manufacturing defects?",
    "Which manufacturing area has the lowest yield?",
    "Are there any concerning production trends?",
    "Which equipment should we investigate?",
    "Which shift has the highest defect rate?",
    "What manufacturing problem should we prioritize?",
    "How much could we save by reducing scrap by 20%?",
]
INTENTS = ["line_scrap", "defects", "area_yield", "trends", "equipment", "shift", "priority", "savings", "unknown"]


def detect_intent(question):
    q = question.lower()
    if "scrap" in q and any(w in q for w in ["save", "saving", "reducing", "reduce"]):
        return "savings"
    if any(w in q for w in ["priorit", "highest cost", "highest-cost", "expensive"]):
        return "priority"
    if "shift" in q:
        return "shift"
    if any(w in q for w in ["equipment", "machine", "controller"]):
        return "equipment"
    if "line" in q and "scrap" in q:
        return "line_scrap"
    if "area" in q and any(w in q for w in ["yield", "fpy"]):
        return "area_yield"
    if any(w in q for w in ["trend", "concerning", "deteriorat"]):
        return "trends"
    if "defect" in q and any(w in q for w in ["top", "common", "three", "3"]):
        return "defects"
    return "unknown"


def answer_question(question, production, defects, config=None, period=None, intent_override=None):
    config = config or Thresholds()
    if period is None:
        period = (f"{production.timestamp.min():%Y-%m-%d} through {production.timestamp.max():%Y-%m-%d}"
                  if not production.empty else "No production dates in selection")
    prefix = f"**Reporting period:** {period}. Current operational filters apply.\n\n"
    limitations = ("\n\n**Limitations:** Synthetic data; observed associations are not verified root causes. "
                   "Rate rankings use all defects and require the configured minimum units. "
                   "The defect-category filter affects defect counts and defect-cost priorities only. "
                   "Product mix may confound comparisons; tied rankings show the first identifier alphabetically.")
    kpi = calculate_kpis(production)
    if not kpi["units_inspected"]:
        return prefix + "**Answer:** No inspected units in this selection. Rates are undefined.\n\n**Action:** Expand or reset the filters." + limitations
    intent = intent_override if intent_override in INTENTS else detect_intent(question)
    if intent == "savings":
        match = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:%|percent)", question.lower())
        reduction = float(match.group(1)) / 100 if match else .20
        if not 0 <= reduction <= 1:
            body = "**Answer:** Use a scrap reduction between 0% and 100%.\n\n**Action:** Revise the assumption."
        else:
            body = (f"**Answer:** A hypothetical {reduction:.1%} scrap reduction is worth **${kpi['scrap_cost'] * reduction:,.2f}** "
                    f"over this reporting period.\n\n**Evidence:** ${kpi['scrap_cost']:,.2f} baseline scrap cost × {reduction:.1%}. "
                    "This is gross avoided cost, before implementation or operating costs; 20% is assumed when omitted."
                    "\n\n**Action:** Use the ROI calculator to test annualization and costs; validate achievable reduction in a pilot.")
    elif intent in ["line_scrap", "area_yield", "equipment", "shift"]:
        dimension, metric, ascending = {
            "line_scrap": ("line", "scrap_rate", False), "area_yield": ("area", "fpy", True),
            "equipment": ("equipment", "scrap_rate", False), "shift": ("shift", "defect_rate", False),
        }[intent]
        grouped = group_metrics(production, dimension)
        eligible = grouped[grouped.units_inspected >= config.min_units].sort_values([metric, dimension], ascending=[ascending, True])
        if eligible.empty:
            body = f"**Answer:** Insufficient data: no {dimension} has {config.min_units:,} inspected units.\n\n**Action:** Expand the selection."
        else:
            row = eligible.iloc[0]
            quantity = {"scrap_rate": "scrapped_units", "fpy": "first_pass_accepted", "defect_rate": "defective_units"}[metric]
            body = (f"**Answer:** **{row[dimension]}** has the {'lowest' if ascending else 'highest'} "
                    f"{metric.replace('_', ' ').replace('fpy', 'first-pass yield')} at **{row[metric]:.2%}** among eligible selected groups."
                    f"\n\n**Evidence:** {row[quantity]:,.0f} / {row.units_inspected:,.0f} inspected units; "
                    f"${row.scrap_cost:,.2f} scrap cost and ${row.rework_cost:,.2f} rework cost."
                    "\n\n**Action:** Review defect samples, product mix, settings and maintenance history before changing the process.")
    elif intent in ["defects", "priority"]:
        summary = defect_summary(defects)
        summary = summary[summary.defective_units > 0]
        if summary.empty:
            body = "**Answer:** No defects in the selected attribution scope.\n\n**Action:** Review the category filters."
        elif intent == "priority":
            row = summary.sort_values(["quality_cost", "defect_category"], ascending=[False, True]).iloc[0]
            body = (f"**Answer:** Prioritize investigating **{row.defect_category}**, the highest-cost selected defect."
                    f"\n\n**Evidence:** ${row.quality_cost:,.2f} = ${row.scrap_cost:,.2f} scrap + ${row.rework_cost:,.2f} rework; "
                    f"{row.defective_units:,.0f} defective units.\n\n**Action:** Confirm defect labels and segment by equipment, "
                    "product and shift. Rank pilot options by value, data readiness, feasibility and risk.")
        else:
            items = "; ".join(f"{r.defect_category}: {r.defective_units:,.0f} units" for r in summary.head(3).itertuples())
            body = (f"**Answer / evidence:** Top selected primary defects: **{items}**. "
                    "Counts represent distinct rejected units, each assigned one primary category."
                    "\n\n**Action:** Validate the Pareto with inspection examples and investigate the largest contributors.")
    elif intent == "trends":
        signals = [r for r in generate_insights(production, defects, config) if r["kind"] in ["trend", "improvement", "insufficient"]]
        evidence = "\n".join(f"- {r['title']}: {r['evidence']}" for r in signals)
        body = ("**Answer:** " + ("Trend comparisons and screening status:" if signals else "No trend crossed the configured screening thresholds.")
                + f"\n\n**Evidence:** Adjacent {config.window_days}-day windows; minimum {config.min_units:,} units and "
                f"{config.min_days} production days per window; line defect increase threshold {config.defect_increase_pp:.1f} pp; "
                f"yield change threshold {config.yield_change_pp:.1f} pp.\n{evidence}"
                " Longer selections also compare the first and latest windows to screen for gradual drift."
                "\n\n**Action:** Review the daily chart and confirm changes against process records. "
                "These are threshold screens, not statistical significance tests or evidence of stability.")
    else:
        body = ("**Answer:** I cannot answer that with a verified template. I support scrap by line, top defects, "
                "yield by area, trends, equipment, shifts, cost priorities and scrap savings."
                "\n\n**Action:** Choose an example question or use the dashboard. I cannot confirm root cause or query arbitrary data.")
    return prefix + body + limitations
