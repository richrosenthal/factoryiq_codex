"""Interpretable screening rules, not trained ML or proof of causation."""
from dataclasses import dataclass
import pandas as pd
from src.analytics import calculate_kpis, group_metrics, defect_summary


@dataclass(frozen=True)
class Thresholds:
    min_units: int = 1000
    min_days: int = 7
    window_days: int = 14
    target_fpy: float = .95
    defect_increase_pp: float = 1.5
    yield_change_pp: float = 1.0
    scrap_multiple: float = 1.5


def generate_insights(production, defects, config=None):
    config = config or Thresholds()
    results = []

    def add(kind, title, evidence, action, severity="review"):
        results.append({"kind": kind, "title": title, "evidence": evidence,
                        "action": action, "severity": severity})

    total = calculate_kpis(production)
    if total["units_inspected"] < config.min_units:
        add("insufficient", "Insufficient production sample",
            f"{total['units_inspected']:,.0f} units; screening requires at least {config.min_units:,}.",
            "Expand the reporting period or selection before ranking process signals.", "info")
        return results
    areas = group_metrics(production, "area")
    for row in areas[(areas.units_inspected >= config.min_units) & (areas.fpy < config.target_fpy)].sort_values("fpy").itertuples():
        add("area", f"{row.area} is below the yield target",
            f"FPY {row.fpy:.2%} vs target {config.target_fpy:.1%}; {row.units_inspected:,.0f} units.",
            "Stratify by product, shift and primary defect; confirm measurement consistency.")
    equipment = group_metrics(production, "equipment")
    for row in equipment[equipment.units_inspected >= config.min_units].sort_values("scrap_rate", ascending=False).itertuples():
        peer_units = total["units_inspected"] - row.units_inspected
        peer_scrap = total["scrapped_units"] - row.scrapped_units
        if peer_units >= config.min_units:
            peer_rate = peer_scrap / peer_units
            if row.scrap_rate >= peer_rate * config.scrap_multiple and row.scrap_rate - peer_rate >= .005:
                add("equipment", f"Investigate {row.equipment}",
                    f"Scrap {row.scrap_rate:.2%} vs other selected equipment {peer_rate:.2%}; "
                    f"{row.scrapped_units:,.0f}/{row.units_inspected:,.0f} units; ${row.scrap_cost:,.0f} scrap cost.",
                    "Review tooling, calibration, illumination and product mix. Association is not root cause.")
    last = production.timestamp.max().normalize()
    recent_start = last - pd.Timedelta(days=config.window_days - 1)
    previous_start = recent_start - pd.Timedelta(days=config.window_days)
    recent = production[production.timestamp >= recent_start]
    previous = production[(production.timestamp >= previous_start) & (production.timestamp < recent_start)]

    def sufficient(frame):
        return (frame.units_inspected.sum() >= config.min_units
                and frame.timestamp.dt.normalize().nunique() >= config.min_days)

    if sufficient(recent) and sufficient(previous):
        recent_kpi, previous_kpi = calculate_kpis(recent), calculate_kpis(previous)
        change = (recent_kpi["fpy"] - previous_kpi["fpy"]) * 100
        if abs(change) >= config.yield_change_pp:
            add("trend", "First-pass yield " + ("deteriorated" if change < 0 else "improved"),
                f"Latest {config.window_days}-day window {recent_kpi['fpy']:.2%} vs previous {previous_kpi['fpy']:.2%} "
                f"({change:+.2f} percentage points).",
                "Check product mix and process changes before attributing the change to an intervention.")
        a, b = group_metrics(recent, "line"), group_metrics(previous, "line")
        merged = a.merge(b, on="line", suffixes=("_recent", "_prior"))
        for row in merged.itertuples():
            r = recent[recent.line == row.line]
            p = previous[previous.line == row.line]
            if sufficient(r) and sufficient(p):
                increase = (row.defect_rate_recent - row.defect_rate_prior) * 100
                if increase >= config.defect_increase_pp:
                    add("trend", f"{row.line} defect rate increased",
                        f"Latest {config.window_days} days {row.defect_rate_recent:.2%} vs prior {row.defect_rate_prior:.2%}; "
                        f"+{increase:.2f} percentage points; {row.units_inspected_recent:,.0f} recent units.",
                        "Compare settings, tooling, lots and inspection thresholds across the two windows.")
        # Improvement is screened by area, using the same adjacent windows.
        area_recent = group_metrics(recent, "area")
        area_previous = group_metrics(previous, "area")
        for row in area_recent.merge(area_previous, on="area", suffixes=("_recent", "_prior")).itertuples():
            if sufficient(recent[recent.area == row.area]) and sufficient(previous[previous.area == row.area]):
                delta = (row.fpy_recent - row.fpy_prior) * 100
                if delta >= config.yield_change_pp:
                    add("improvement", f"{row.area} yield improved",
                        f"Latest {config.window_days} days {row.fpy_recent:.2%} vs prior {row.fpy_prior:.2%}; +{delta:.2f} pp.",
                        "Verify the intervention timing and sustain the change through a monitored trial.", "positive")
    else:
        add("insufficient", "Insufficient history for trend comparisons",
            f"Each adjacent {config.window_days}-day window needs {config.min_units:,} units and {config.min_days} production days.",
            "Expand the date range; absence of an alert does not establish process stability.", "info")
    # A first-window baseline also exposes gradual drift hidden by adjacent windows.
    first_start = production.timestamp.min().normalize()
    first_end = first_start + pd.Timedelta(days=config.window_days)
    baseline = production[production.timestamp < first_end]
    if first_end < previous_start and sufficient(baseline) and sufficient(recent):
        initial, latest = calculate_kpis(baseline), calculate_kpis(recent)
        delta = (latest["fpy"] - initial["fpy"]) * 100
        add("trend", "Longer-horizon yield comparison",
            f"First {config.window_days} selected days {initial['fpy']:.2%} vs latest {config.window_days} days {latest['fpy']:.2%}; "
            f"{delta:+.2f} pp. Descriptive comparison, not a threshold alert.",
            "Check the trend by product and area; opposing area changes can hide deterioration in the total.", "info")
        for dimension in ["line", "area"]:
            comparison = group_metrics(recent, dimension).merge(group_metrics(baseline, dimension), on=dimension, suffixes=("_recent", "_baseline"))
            for _, row in comparison.iterrows():
                label = row[dimension]
                if not (sufficient(recent[recent[dimension] == label]) and sufficient(baseline[baseline[dimension] == label])):
                    continue
                defect_delta = (row.defect_rate_recent - row.defect_rate_baseline) * 100
                if dimension == "line" and defect_delta >= config.defect_increase_pp:
                    add("trend", f"{label} deteriorated against the early baseline",
                        f"Defects {row.defect_rate_baseline:.2%} → {row.defect_rate_recent:.2%}; +{defect_delta:.2f} pp "
                        f"between the first and latest {config.window_days}-day windows.",
                        "Review the time series and change history; validate measurement and product-mix consistency.")
                if dimension == "area" and -defect_delta >= config.yield_change_pp:
                    add("improvement", f"{label} improved against the early baseline",
                        f"FPY {row.fpy_baseline:.2%} → {row.fpy_recent:.2%}; {-defect_delta:+.2f} pp "
                        f"between the first and latest {config.window_days}-day windows.",
                        "Confirm intervention timing and sustain the gain; this comparison alone cannot establish causality.", "positive")
    low_sample = sum((group_metrics(production, dim).units_inspected < config.min_units).sum() for dim in ["line", "area", "equipment"])
    if low_sample:
        add("insufficient", "Some groups are below the sample threshold",
            f"{low_sample} line/area/equipment groups have fewer than {config.min_units:,} units.",
            "These groups are excluded from the corresponding rate screens.", "info")
    costs = defect_summary(defects).sort_values("quality_cost", ascending=False)
    if not costs.empty and costs.iloc[0].quality_cost > 0:
        top = costs.iloc[0]
        add("priority", f"Highest-cost selected defect: {top.defect_category}",
            f"${top.quality_cost:,.2f} = ${top.scrap_cost:,.2f} scrap + ${top.rework_cost:,.2f} rework; "
            f"{top.defective_units:,.0f} defective units.",
            "Start with defect confirmation and a focused Pareto review. Cost indicates priority, not recoverable savings.")
    return results
