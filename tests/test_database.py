"""Creates isolated tables and reads data back using an explicit test database."""
import os
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row

from gdie import data, db
from gdie.config import ML_COLUMNS


@pytest.fixture
def isolated_connection(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run the PostgreSQL integration test")
    schema = f"gdie_test_{uuid4().hex}"

    def connect():
        return psycopg.connect(url, row_factory=dict_row, options=f"-c search_path={schema}")

    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            monkeypatch.setattr(db, "connect", connect)
            monkeypatch.setattr(data, "connect", connect)
            yield connect
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_tables_load_back_as_long_and_panel(isolated_connection):
    db.init_schema()
    db.init_schema()  # running twice is safe
    with isolated_connection() as conn:
        ids = {}
        for iso3, name in [("IND", "India"), ("NOR", "Norway")]:
            ids[iso3] = conn.execute(
                "INSERT INTO countries (iso3_code, country_name, region_name, income_group_name) "
                "VALUES (%s, %s, 'R', 'I') RETURNING country_id", (iso3, name)).fetchone()["country_id"]
        for iso3, country_id in ids.items():
            for year in (2000, 2001):
                conn.execute(
                    "INSERT INTO health_data (country_id, observation_year, life_expectancy_years, "
                    "data_source, source_api_url) VALUES (%s, %s, %s, 'test', 'test')",
                    (country_id, year, 60.0 + year - 2000))
    long = data.load_long()
    assert len(long) == 4 and set(long.key) == {"life_expectancy_years"} and long["value"].dtype == float
    panel = data.load_panel()
    assert len(panel) == 4 and set(ML_COLUMNS.values()) <= set(panel.columns)
    assert data.last_update() is not None
