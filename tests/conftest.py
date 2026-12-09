import pandas as pd
import pytest


@pytest.fixture
def manual_data():
    # 300 units = 250 first-pass + 30 recovered rework + 20 scrap.
    production = pd.DataFrame([
        {"batch_id": 1, "timestamp": pd.Timestamp("2026-01-01 06:00"), "area": "A", "line": "L1", "equipment": "E1", "inspection_system": "I1", "shift": "Shift 1", "product": "P", "units_inspected": 100, "first_pass_accepted": 90, "reworked_units": 6, "scrapped_units": 4, "cost_per_scrapped_unit": 10., "cost_per_reworked_unit": 2., "scrap_cost": 40., "rework_cost": 12., "downtime_minutes": 10.},
        {"batch_id": 2, "timestamp": pd.Timestamp("2026-01-02 22:00"), "area": "B", "line": "L2", "equipment": "E2", "inspection_system": "I2", "shift": "Shift 3", "product": "Q", "units_inspected": 200, "first_pass_accepted": 160, "reworked_units": 24, "scrapped_units": 16, "cost_per_scrapped_unit": 20., "cost_per_reworked_unit": 3., "scrap_cost": 320., "rework_cost": 72., "downtime_minutes": 20.},
    ])
    defects = pd.DataFrame([
        {"batch_id": 1, "defect_category": "Scratches", "reworked_units": 6, "scrapped_units": 4, "defective_units": 10, "scrap_cost": 40., "rework_cost": 12.},
        {"batch_id": 2, "defect_category": "Alignment", "reworked_units": 24, "scrapped_units": 16, "defective_units": 40, "scrap_cost": 320., "rework_cost": 72.},
    ])
    return production, defects


@pytest.fixture(scope="session")
def generated_data():
    from src.data_generator import generate_data
    return generate_data()
