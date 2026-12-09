import pandas as pd
import pytest
from src.analytics import calculate_kpis, group_metrics, filter_data, daily_metrics, defect_summary
from src.data_generator import validate_data, generate_data
from src.database import write_database, load_database


def test_manually_verified_weighted_kpis(manual_data):
    p, d = manual_data
    validate_data(p, d)
    k = calculate_kpis(p)
    assert k["units_inspected"] == 300
    assert k["fpy"] == pytest.approx(250 / 300)  # not (90% + 80%) / 2
    assert k["scrap_rate"] == pytest.approx(20 / 300)
    assert k["rework_rate"] == .10
    assert k["defect_rate"] == pytest.approx(50 / 300)
    assert k["scrap_cost"] == 360
    assert k["rework_cost"] == 84
    assert k["quality_cost"] == 444
    assert k["downtime_hours"] == .5


def test_generated_reconciliation_and_dimensions(generated_data):
    p, d = generated_data
    validate_data(p, d)
    assert len(p) == 90 * 16 * 3
    assert p.timestamp.dt.normalize().nunique() == 90
    assert p.area.nunique() == 8
    assert p.inspection_system.nunique() == 16
    assert p["shift"].nunique() == 3
    assert (p.units_inspected == p.first_pass_accepted + p.reworked_units + p.scrapped_units).all()
    assert d.defective_units.sum() == p.reworked_units.sum() + p.scrapped_units.sum()
    assert d.scrap_cost.sum() == p.scrap_cost.sum()
    assert d.rework_cost.sum() == p.rework_cost.sum()


def test_reproducible():
    first = generate_data(days=2)
    second = generate_data(days=2)
    for a, b in zip(first, second):
        pd.testing.assert_frame_equal(a, b)


def test_rejects_double_counting(manual_data):
    p, d = manual_data
    p.loc[0, "scrapped_units"] += 1
    with pytest.raises(ValueError, match="reconcile"):
        validate_data(p, d)


def test_rejects_duplicate_and_orphan_facts(manual_data):
    p, d = manual_data
    with pytest.raises(ValueError, match="Duplicate"):
        validate_data(p, pd.concat([d, d.iloc[[0]]]))
    d.loc[0, "batch_id"] = 99
    with pytest.raises(ValueError, match="Orphan"):
        validate_data(p, d)


@pytest.mark.parametrize("column,value", [("scrap_cost", -1), ("rework_cost", float('nan')), ("units_inspected", 1.5)])
def test_rejects_invalid_values(manual_data, column, value):
    p, d = manual_data
    p[column] = p[column].astype(float)
    p.loc[0, column] = value
    with pytest.raises(ValueError):
        validate_data(p, d)


def test_filters_end_date_inclusive_and_preserves_denominators(manual_data):
    p, d = manual_data
    filtered, failures = filter_data(p, d, "2026-01-02", "2026-01-02", area=["B"], shift=["Shift 3"])
    assert filtered.batch_id.tolist() == [2]
    assert failures.defective_units.sum() == 40
    filtered, failures = filter_data(p, d, categories=["Alignment"])
    assert calculate_kpis(filtered)["units_inspected"] == 300
    assert failures.defective_units.sum() == 40


@pytest.mark.parametrize("dimension,value", [("area", "A"), ("line", "L1"), ("equipment", "E1"), ("shift", "Shift 1"), ("product", "P")])
def test_each_dimension_filter(manual_data, dimension, value):
    p, d = filter_data(*manual_data, **{dimension: [value]})
    assert len(p) == len(d) == 1
    assert p.iloc[0].batch_id == 1


def test_empty_and_zero_production(manual_data):
    p, d = manual_data
    empty, defects = filter_data(p, d, area=[])
    assert empty.empty and defects.empty
    k = calculate_kpis(empty)
    assert k["fpy"] is None and k["scrap_rate"] is None
    assert k["scrap_cost"] == 0
    assert group_metrics(empty, "line").empty
    assert daily_metrics(empty).empty
    assert defect_summary(defects).empty
    p.loc[:, ["units_inspected", "first_pass_accepted", "scrapped_units", "reworked_units", "scrap_cost", "rework_cost"]] = 0
    assert calculate_kpis(p)["rework_rate"] is None
    assert group_metrics(p, "line").scrap_rate.isna().all()


def test_rolling_uses_calendar_and_weighted_counts(manual_data):
    p, _ = manual_data
    daily = daily_metrics(p)
    assert daily.iloc[-1].rolling_fpy == pytest.approx(250 / 300)
    p.loc[1, "timestamp"] = pd.Timestamp("2026-01-10")
    daily = daily_metrics(p)
    assert daily.iloc[-1].rolling_fpy == .8  # old Jan 1 batch is outside 7 days


def test_database_roundtrip(manual_data, tmp_path):
    target = tmp_path / "demo.db"
    write_database(*manual_data, path=target)
    p, d = load_database(target)
    assert calculate_kpis(p)["quality_cost"] == 444
    validate_data(p, d)


def test_injected_patterns(generated_data):
    p, _ = generated_data
    early = p[p.timestamp < pd.Timestamp("2026-09-23")]
    late = p[p.timestamp >= pd.Timestamp("2026-11-24")]
    assert calculate_kpis(late[late.line == "L03"])["defect_rate"] > calculate_kpis(early[early.line == "L03"])["defect_rate"] + .05
    assert group_metrics(p, "equipment").sort_values("scrap_rate").iloc[-1].equipment == "EQ-11"
    alignment = p[p.area.str.startswith("04")]
    assert group_metrics(alignment, "shift").sort_values("defect_rate").iloc[-1]["shift"] == "Shift 3"
    assert calculate_kpis(late)["fpy"] < calculate_kpis(early)["fpy"]
    coating = p[p.area.str.startswith("07")]
    before = coating[coating.timestamp < pd.Timestamp("2026-10-24")]
    after = coating[coating.timestamp >= pd.Timestamp("2026-10-24")]
    assert calculate_kpis(after)["fpy"] > calculate_kpis(before)["fpy"] + .03
