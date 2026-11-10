import pytest
from sqlalchemy import text

from itca_etl import pipeline
from itca_etl.config import load_settings
from itca_etl.db import connect


@pytest.fixture(scope="module")
def dw():
    settings = load_settings()
    pipeline.run(settings)
    return connect(settings.dw_url)


def _all(dw, sql):
    with dw.connect() as conn:
        return conn.execute(text(sql)).mappings().all()


def test_every_student_is_segmented(dw):
    rows = _all(dw, "SELECT count(*) AS n, count(DISTINCT risk_segment) AS segments FROM mining.student_risk_segment")
    assert rows[0]["n"] == 1500 and rows[0]["segments"] == 3


def test_high_risk_segment_predicts_dropout(dw):
    rates = {r["risk_segment"]: float(r["dropout_rate"]) for r in _all(dw, """
        SELECT risk_segment, avg((outcome = 'dropped_out')::int) AS dropout_rate
        FROM mining.student_risk_segment
        WHERE outcome IN ('dropped_out', 'graduated', 'active')
        GROUP BY risk_segment
    """)}
    assert rates["high"] > 2 * rates["low"]
    assert rates["high"] > rates["medium"] > rates["low"]


def test_early_failure_is_positively_correlated_with_dropout(dw):
    overall = _all(dw, "SELECT phi, relative_risk FROM mining.early_failure_correlation WHERE career_key IS NULL")
    assert len(overall) == 1
    assert float(overall[0]["phi"]) > 0.1
    assert float(overall[0]["relative_risk"]) >= 2
    per_career = _all(dw, "SELECT count(*) AS n FROM mining.early_failure_correlation WHERE career_key IS NOT NULL")
    assert per_career[0]["n"] == 6


def test_bottlenecks_are_high_failure_modules(dw):
    flagged = _all(dw, """
        SELECT m.module_code, b.failure_rate, b.dropout_lift
        FROM mining.bottleneck_module b JOIN dw.dim_module m USING (module_key)
        WHERE b.is_bottleneck
    """)
    assert flagged
    assert all(float(r["failure_rate"]) >= 0.30 and float(r["dropout_lift"]) >= 1.2 for r in flagged)
