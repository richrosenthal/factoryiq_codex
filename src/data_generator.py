"""Reproducible, reconciled synthetic data; no company data is used."""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
VERSION = "1"
START_DATE = "2026-09-09"
DAYS = 90
DEFECTS = ["Surface scratches", "Surface contamination", "Dimensional nonconformances",
           "Assembly defects", "Alignment defects", "Cosmetic defects"]
AREAS = ["01 · Precision machining", "02 · Surface finishing", "03 · Optical assembly",
         "04 · Alignment", "05 · Electronics", "06 · Final assembly",
         "07 · Coating", "08 · Final inspection"]


def generate_data(seed: int = SEED, days: int = DAYS, start: str = START_DATE):
    """One batch per inspection system per shift per day; one primary defect per failure.

    Rework is final recovered disposition; no reworked unit also appears in scrap.
    Inspection timestamps are within the named calendar day (06:00, 14:00, 22:00).
    """
    if days < 1:
        raise ValueError("days must be positive")
    rng = np.random.default_rng(seed)
    batches, failures = [], []
    products = {"Sensor module": (48., 8.), "Optical assembly": (125., 18.),
                "Precision housing": (32., 6.), "Control module": (82., 12.)}
    for day, date in enumerate(pd.date_range(start, periods=days)):
        for idx in range(16):
            area_idx = idx // 2
            for shift, hour in [("Shift 1", 6), ("Shift 2", 14), ("Shift 3", 22)]:
                batch_id = len(batches) + 1
                product = rng.choice(list(products))
                unit_cost, rework_cost = products[product]
                units = int(rng.integers(230, 510))
                p = .024 + .00013 * day  # gradual site-wide FPY deterioration
                if idx == 2:
                    p += .0011 * day  # Line L03 deteriorates
                if idx == 10:
                    p += .055  # EQ-11 elevated failure and scrap propensity
                if area_idx == 3 and shift == "Shift 3":
                    p += .065  # shift-associated issue in alignment
                if area_idx == 6:
                    p += .052 if day < 45 else -.012  # simulated intervention
                p = float(np.clip(p + rng.normal(0, .004), .005, .25))
                rejected = int(rng.binomial(units, p))
                scrap_probability = .70 if idx == 10 else .32
                scrap = int(rng.binomial(rejected, scrap_probability))
                rework = rejected - scrap
                weights = np.array([.23, .19, .21, .14, .13, .10])
                if idx == 2:
                    weights[2] += .5
                if area_idx == 3 and shift == "Shift 3":
                    weights[4] += .7
                if area_idx == 6:
                    weights[1] += .6
                weights /= weights.sum()
                by_scrap = rng.multinomial(scrap, weights)
                by_rework = rng.multinomial(rework, weights)
                batches.append({
                    "batch_id": batch_id, "timestamp": date + pd.Timedelta(hours=hour),
                    "area": AREAS[area_idx], "line": f"L{idx + 1:02}",
                    "equipment": f"EQ-{idx + 1:02}", "inspection_system": f"INS-{idx + 1:02}",
                    "shift": shift, "product": product, "units_inspected": units,
                    "first_pass_accepted": units - rejected, "reworked_units": rework,
                    "scrapped_units": scrap, "cost_per_scrapped_unit": unit_cost,
                    "cost_per_reworked_unit": rework_cost,
                    "scrap_cost": scrap * unit_cost, "rework_cost": rework * rework_cost,
                    "downtime_minutes": round(float(rng.gamma(1.7, 4) + rejected * .17), 2),
                })
                for category, s, r in zip(DEFECTS, by_scrap, by_rework):
                    failures.append({"batch_id": batch_id, "defect_category": category,
                                     "scrapped_units": int(s), "reworked_units": int(r),
                                     "defective_units": int(s + r),
                                     "scrap_cost": float(s * unit_cost),
                                     "rework_cost": float(r * rework_cost)})
    production, defects = pd.DataFrame(batches), pd.DataFrame(failures)
    validate_data(production, defects)
    return production, defects


def validate_data(production: pd.DataFrame, defects: pd.DataFrame):
    """Fail fast on negative quantities, duplicate keys, orphan defects or imbalances."""
    if production.batch_id.duplicated().any() or defects.duplicated(["batch_id", "defect_category"]).any():
        raise ValueError("Duplicate fact keys")
    quantities = ["units_inspected", "first_pass_accepted", "reworked_units", "scrapped_units"]
    costs = ["cost_per_scrapped_unit", "cost_per_reworked_unit", "scrap_cost", "rework_cost", "downtime_minutes"]
    numeric = production[quantities + costs]
    if not np.isfinite(numeric.to_numpy()).all() or (numeric < 0).any().any():
        raise ValueError("Production values must be finite and nonnegative")
    if (production[quantities] % 1 != 0).any().any():
        raise ValueError("Unit quantities must be integers")
    if not (production.units_inspected == production.first_pass_accepted + production.reworked_units + production.scrapped_units).all():
        raise ValueError("Production quantities do not reconcile")
    for disposition in ["scrap", "rework"]:
        quantity = "scrapped_units" if disposition == "scrap" else "reworked_units"
        if not np.allclose(production[f"{disposition}_cost"], production[quantity] * production[f"cost_per_{quantity[:-1]}"]):
            raise ValueError("Production costs do not reconcile")
    defect_numeric = defects[["defective_units", "scrapped_units", "reworked_units", "scrap_cost", "rework_cost"]]
    if not np.isfinite(defect_numeric.to_numpy()).all() or (defect_numeric < 0).any().any():
        raise ValueError("Defect quantities and costs must be finite and nonnegative")
    if (defects[["defective_units", "scrapped_units", "reworked_units"]] % 1 != 0).any().any():
        raise ValueError("Defect counts must be integers")
    if not set(defects.batch_id).issubset(set(production.batch_id)):
        raise ValueError("Orphan defect rows")
    if not (defects.defective_units == defects.reworked_units + defects.scrapped_units).all():
        raise ValueError("Defect dispositions do not reconcile")
    grouped = defects.groupby("batch_id").sum(numeric_only=True).reindex(production.batch_id, fill_value=0)
    for column in ["reworked_units", "scrapped_units", "scrap_cost", "rework_cost"]:
        if not np.allclose(grouped[column].to_numpy(), production[column].to_numpy()):
            raise ValueError(f"Defects do not reconcile with production: {column}")


if __name__ == "__main__":
    from src.database import write_database, DEFAULT_DB
    p, d = generate_data()
    write_database(p, d, DEFAULT_DB)
    p.to_csv(DEFAULT_DB.parent / "production.csv", index=False)
    d.to_csv(DEFAULT_DB.parent / "defects.csv", index=False)
    print(f"Generated {len(p):,} batches and {len(d):,} defect records at {DEFAULT_DB}")
