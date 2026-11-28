"""PostgreSQL connection and schema creation."""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

SCHEMA_FILES = [
    "create_countries_table.sql", "create_economy_data_table.sql", "create_health_data_table.sql",
    "create_education_data_table.sql", "create_technology_data_table.sql",
    "create_demographics_data_table.sql", "create_ml_examples_table.sql",
    "create_ml_model_selection_table.sql",
]


def connect() -> psycopg.Connection:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env and edit it.")
    return psycopg.connect(url, row_factory=dict_row)


def init_schema() -> None:
    """Create all tables from database/*.sql (safe to run repeatedly)."""
    with connect() as conn:
        for name in SCHEMA_FILES:
            conn.execute((ROOT / "database" / name).read_text(encoding="utf-8"))
