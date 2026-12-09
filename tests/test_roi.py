import pytest
from src.roi import calculate_roi


def test_manual_roi():
    r = calculate_roi(36500, 7300, 365, .2, .5, 10, 50, 12000, 1200)
    # scrap 7300 + rework 3650 + capacity 6000 = 16950 gross; 15750 net.
    assert r["annual_savings"] == 16950
    assert r["monthly_savings"] == 1412.5
    assert r["annual_net_savings"] == 15750
    assert r["payback_months"] == pytest.approx(12000 / 1312.5)
    assert r["first_year_roi"] == .3125


def test_no_benefits_and_no_investment():
    r = calculate_roi(0, 0, 30, engineering_hours_monthly=0, implementation_cost=0, annual_operating_cost=0)
    assert r["annual_savings"] == 0
    assert r["first_year_roi"] is None
    assert r["payback_months"] is None


def test_nonpositive_net_no_payback():
    r = calculate_roi(0, 0, 30, engineering_hours_monthly=0)
    assert r["annual_net_savings"] == -2400
    assert r["payback_months"] is None


@pytest.mark.parametrize("kw", [{"baseline_days": 0}, {"scrap_reduction": 1.1}, {"rework_reduction": -.1}, {"hourly_cost": -1}, {"implementation_cost": float('nan')}, {"annual_operating_cost": float('inf')}])
def test_invalid_inputs(kw):
    args = dict(scrap_cost=100, rework_cost=20, baseline_days=30)
    args.update(kw)
    with pytest.raises(ValueError):
        calculate_roi(**args)
