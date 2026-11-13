import pytest
from sqlalchemy import text

from itca_etl import load, pipeline
from itca_etl.config import load_settings
from itca_etl.db import connect

COUNTED_TABLES = [
    "dw.dim_time", "dw.dim_student", "dw.dim_career", "dw.dim_campus_modality", "dw.dim_module",
    "mart_enrollment.fact_enrollment", "mart_performance.fact_performance",
    "olap.ind_cohort_dropout", "olap.ind_module_failure", "olap.ind_enrollment_variation",
]


@pytest.fixture(scope="module")
def settings():
    return load_settings()


@pytest.fixture(scope="module")
def dw(settings):
    return connect(settings.dw_url)


def _counts(dw):
    with dw.connect() as conn:
        return {t: conn.execute(text(f"SELECT count(*) FROM {t}")).scalar_one() for t in COUNTED_TABLES}


def _last_run(dw):
    with dw.connect() as conn:
        return conn.execute(text("SELECT status, rows_loaded, error_message FROM etl.run_log "
                                 "ORDER BY run_id DESC LIMIT 1")).one()


def test_pipeline_is_repeatable(settings, dw):
    assert pipeline.run(settings) == 0
    first = _counts(dw)
    assert pipeline.run(settings) == 0
    assert _counts(dw) == first
    assert first["dw.dim_student"] == 1500
    assert first["dw.dim_time"] == 14
    assert first["mart_enrollment.fact_enrollment"] == 7161
    assert _last_run(dw).status == "success"


def test_warehouse_contains_no_personal_data(dw):
    with dw.connect() as conn:
        columns = set(conn.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_schema = 'dw'")).scalars())
        pseudo_lengths = set(conn.execute(text("SELECT DISTINCT length(pseudo_id) FROM dw.dim_student")).scalars())
    assert not columns & {"student_code", "first_name", "last_name", "birth_date", "municipality"}
    assert pseudo_lengths == {64}


def test_fact_measures_are_consistent(dw):
    with dw.connect() as conn:
        mismatches = conn.execute(text("""
            SELECT count(*) FROM mart_enrollment.fact_enrollment
            WHERE passed_modules + failed_modules > enrolled_modules
               OR (is_withdrawn AND passed_modules + failed_modules > 0)
        """)).scalar_one()
        dropout_points = conn.execute(text(
            "SELECT count(*) FROM mart_enrollment.fact_enrollment WHERE is_dropout_point")).scalar_one()
    assert mismatches == 0
    assert dropout_points == 324


def test_failed_run_rolls_back(settings, dw, monkeypatch):
    before = _counts(dw)

    def explode(*args, **kwargs):
        raise RuntimeError("simulated failure while loading facts")

    monkeypatch.setattr(load, "load_facts", explode)
    with pytest.raises(RuntimeError):
        pipeline.run(settings)

    assert _counts(dw) == before
    status, _, error = _last_run(dw)
    assert status == "failed" and "simulated failure" in error
