import os

import psycopg
import pytest

import main

TEST_DB = "itca_seed_test"
ADMIN_URL = os.environ.get("TEST_ADMIN_URL")


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    if not ADMIN_URL:
        pytest.skip("TEST_ADMIN_URL not set")
    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
        admin.execute(f"CREATE DATABASE {TEST_DB}")
    url = ADMIN_URL.rsplit("/", 1)[0] + f"/{TEST_DB}"
    with psycopg.connect(url) as conn:
        with open("/database/oltp_schema.sql", encoding="utf-8") as schema:
            conn.execute(schema.read())
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("CSV_PATH", str(tmp_path / "historical.csv"))
    monkeypatch.setenv("NUM_STUDENTS", "300")
    yield url
    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")


def _counts(url):
    with psycopg.connect(url) as conn:
        return {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                for t in ("student", "enrollment", "student_module", "academic_period")}


def test_main_seeds_oltp(test_database, tmp_path):
    assert main.main() == 0
    counts = _counts(test_database)
    assert counts["student"] > 0 and counts["enrollment"] > counts["student"]
    assert counts["academic_period"] == 14
    assert (tmp_path / "historical.csv").exists()


def test_main_is_idempotent(test_database):
    main.main()
    first = _counts(test_database)
    assert main.main() == 0
    assert _counts(test_database) == first
