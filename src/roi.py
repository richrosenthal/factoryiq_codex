"""Hypothetical benefits, separate from observed synthetic baseline costs."""
import math


def calculate_roi(scrap_cost, rework_cost, baseline_days, scrap_reduction=.20,
                  rework_reduction=.15, engineering_hours_monthly=8., hourly_cost=65.,
                  implementation_cost=12000., annual_operating_cost=2400.):
    values = [scrap_cost, rework_cost, baseline_days, scrap_reduction, rework_reduction,
              engineering_hours_monthly, hourly_cost, implementation_cost, annual_operating_cost]
    if any(not math.isfinite(v) or v < 0 for v in values) or baseline_days <= 0:
        raise ValueError("Inputs must be finite and nonnegative; baseline_days must be positive")
    if scrap_reduction > 1 or rework_reduction > 1:
        raise ValueError("Reduction fractions must be between 0 and 1")
    scrap_savings = scrap_cost / baseline_days * 365 * scrap_reduction
    rework_savings = rework_cost / baseline_days * 365 * rework_reduction
    labor_savings = engineering_hours_monthly * hourly_cost * 12
    annual = scrap_savings + rework_savings + labor_savings
    net = annual - annual_operating_cost
    payback = implementation_cost / (net / 12) if net > 0 else None
    first_year = (net - implementation_cost) / implementation_cost if implementation_cost > 0 else None
    return {"annual_scrap_savings": scrap_savings, "annual_rework_savings": rework_savings,
            "annual_engineering_capacity_value": labor_savings, "monthly_savings": annual / 12,
            "annual_savings": annual, "annual_net_savings": net, "payback_months": payback,
            "first_year_roi": first_year}
