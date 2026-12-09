"""Weighted KPIs and explicit filter scopes. Rates are fractions, never mean-of-means."""
import pandas as pd

SUM_COLUMNS = ["units_inspected", "first_pass_accepted", "reworked_units", "scrapped_units",
               "scrap_cost", "rework_cost", "downtime_minutes"]


def safe_ratio(numerator, denominator):
    return float(numerator / denominator) if denominator > 0 else None


def calculate_kpis(production):
    result = {column: float(production[column].sum()) for column in SUM_COLUMNS}
    units = result["units_inspected"]
    result.update({
        "fpy": safe_ratio(result["first_pass_accepted"], units),
        "scrap_rate": safe_ratio(result["scrapped_units"], units),
        "rework_rate": safe_ratio(result["reworked_units"], units),
        "defect_rate": safe_ratio(result["scrapped_units"] + result["reworked_units"], units),
        "quality_cost": result["scrap_cost"] + result["rework_cost"],
        "downtime_hours": result["downtime_minutes"] / 60,
        "batches": len(production),
    })
    return result


def filter_data(production, defects, start=None, end=None, categories=None, **dimensions):
    """Operational filters affect both tables. Categories affect attribution only.

    Category filtering never removes the accepted units from rate denominators.
    None means all; [] explicitly selects none.
    """
    selected = production.copy()
    if start is not None:
        selected = selected[selected.timestamp >= pd.Timestamp(start).normalize()]
    if end is not None:
        selected = selected[selected.timestamp < pd.Timestamp(end).normalize() + pd.Timedelta(days=1)]
    for name, values in dimensions.items():
        if name not in ["area", "line", "equipment", "shift", "product"]:
            raise ValueError(f"Unsupported filter: {name}")
        if values is not None:
            selected = selected[selected[name].isin(values)]
    attributed = defects[defects.batch_id.isin(selected.batch_id)].copy()
    if categories is not None:
        attributed = attributed[attributed.defect_category.isin(categories)]
    return selected, attributed


def group_metrics(production, dimension):
    grouped = production.groupby(dimension, observed=True)[SUM_COLUMNS].sum().reset_index()
    denominator = grouped.units_inspected.where(grouped.units_inspected > 0)
    grouped["fpy"] = grouped.first_pass_accepted / denominator
    grouped["scrap_rate"] = grouped.scrapped_units / denominator
    grouped["rework_rate"] = grouped.reworked_units / denominator
    grouped["defective_units"] = grouped.scrapped_units + grouped.reworked_units
    grouped["defect_rate"] = grouped.defective_units / denominator
    grouped["quality_cost"] = grouped.scrap_cost + grouped.rework_cost
    return grouped


def defect_summary(defects):
    result = defects.groupby("defect_category")[["defective_units", "scrapped_units", "reworked_units", "scrap_cost", "rework_cost"]].sum().reset_index()
    result["quality_cost"] = result.scrap_cost + result.rework_cost
    result = result.sort_values(["defective_units", "defect_category"], ascending=[False, True])
    total = result.defective_units.sum()
    result["cumulative_pct"] = result.defective_units.cumsum() / total * 100 if total else 0.
    return result


def daily_metrics(production):
    frame = production.assign(date=production.timestamp.dt.normalize())
    result = group_metrics(frame, "date").sort_values("date")
    if not result.empty:
        result = result.set_index("date").asfreq("D")
        # Calendar windows with gaps; sum counts before dividing.
        numerator = result.first_pass_accepted.rolling("7D", min_periods=1).sum()
        denominator = result.units_inspected.rolling("7D", min_periods=1).sum()
        result["rolling_fpy"] = numerator / denominator.where(denominator > 0)
        result = result.reset_index()
    else:
        result["rolling_fpy"] = pd.Series(dtype=float)
    return result
