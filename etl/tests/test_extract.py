import pandas as pd
import pytest
from sqlalchemy import text

from itca_etl.config import load_settings
from itca_etl.db import connect
from itca_etl.extract import HISTORICAL_COLUMNS, extract_historical, extract_oltp


@pytest.fixture(scope="module")
def settings():
    return load_settings()


@pytest.fixture(scope="module")
def oltp_engine(settings):
    return connect(settings.oltp_url)


@pytest.fixture(scope="module")
def oltp(oltp_engine):
    return extract_oltp(oltp_engine)


def _count(engine, table):
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()


def test_oltp_row_counts_match_source(oltp, oltp_engine):
    assert len(oltp.students) == _count(oltp_engine, "student")
    assert len(oltp.enrollments) == _count(oltp_engine, "enrollment")
    assert len(oltp.student_modules) == _count(oltp_engine, "student_module")
    assert len(oltp.periods) == 14


def test_oltp_frames_are_denormalized_to_codes(oltp):
    assert {"student_code", "period_code", "career_code", "campus_code", "modality", "shift",
            "status", "is_reinstatement"} <= set(oltp.enrollments.columns)
    assert {"student_code", "period_code", "module_code", "final_grade", "status",
            "attempt_number"} <= set(oltp.student_modules.columns)
    assert {"student_code", "career_code", "admission_period", "birth_date"} <= set(oltp.students.columns)
    assert not any(col.endswith("_id") or col == "id" for frame in vars(oltp).values() for col in frame.columns)


def test_oltp_grades_are_numeric(oltp):
    assert pd.api.types.is_float_dtype(oltp.student_modules["final_grade"])


def test_historical_csv_is_read_raw(settings):
    df = extract_historical(settings.csv_path)
    assert list(df.columns) == HISTORICAL_COLUMNS
    assert len(df) > 0
    assert all(df[col].dtype == object for col in df.columns)
    assert (df["student_code"].str.len() == 6).all(), "leading zeros must be preserved"
