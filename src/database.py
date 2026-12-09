"""SQLite persistence. Application reads static queries in read-only mode."""
from pathlib import Path
import sqlite3
import pandas as pd
from src.data_generator import generate_data, validate_data, VERSION, SEED

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "factoryiq.db"


def write_database(production, defects, path=DEFAULT_DB):
    validate_data(production, defects)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        production.to_sql("production", connection, if_exists="replace", index=False)
        defects.to_sql("defects", connection, if_exists="replace", index=False)
        pd.DataFrame([{"version": VERSION, "seed": SEED, "synthetic": 1}]).to_sql(
            "metadata", connection, if_exists="replace", index=False)
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS production_id ON production(batch_id)")
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS defect_id ON defects(batch_id, defect_category)")


def load_database(path=DEFAULT_DB):
    path = Path(path)
    if not path.exists():
        write_database(*generate_data(), path=path)
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        production = pd.read_sql_query("SELECT * FROM production ORDER BY batch_id", connection, parse_dates=["timestamp"])
        defects = pd.read_sql_query("SELECT * FROM defects ORDER BY batch_id, defect_category", connection)
    validate_data(production, defects)
    return production, defects
