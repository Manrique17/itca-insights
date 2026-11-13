import os

import pytest
from sqlalchemy import text

from itca_etl import pipeline
from itca_etl.config import load_settings
from itca_etl.db import connect

# GROUPING() bitmasks; a 1 bit means the dimension is rolled up.
ENROLLMENT_ALL = 0b11111
ENROLLMENT_CAREER_PERIOD_MODALITY = 0b00101
PERFORMANCE_MODULE_PERIOD_CAMPUS = 0b000011
PERFORMANCE_CAREER_ONLY = 0b011111


@pytest.fixture(scope="module")
def dw():
    settings = load_settings()
    pipeline.run(settings)
    return connect(settings.dw_url)


def _scalar(dw, sql, **params):
    with dw.connect() as conn:
        return conn.execute(text(sql), params).scalar_one()


def _rows(dw, sql, **params):
    with dw.connect() as conn:
        return {tuple(r[:-1]): r[-1] for r in conn.execute(text(sql), params)}


def test_grand_total_matches_fact_table(dw):
    total = _scalar(dw, "SELECT enrollments FROM olap.cube_enrollment WHERE grouping_id = :g", g=ENROLLMENT_ALL)
    assert total == _scalar(dw, "SELECT count(*) FROM mart_enrollment.fact_enrollment")


def test_slice_career_period_modality_matches_facts(dw):
    cube = _rows(dw, """
        SELECT career_code, period_code, modality, enrollments FROM olap.cube_enrollment
        WHERE grouping_id = :g
    """, g=ENROLLMENT_CAREER_PERIOD_MODALITY)
    facts = _rows(dw, """
        SELECT c.career_code, t.period_code, cm.modality, count(*)
        FROM mart_enrollment.fact_enrollment f
        JOIN dw.dim_career c USING (career_key)
        JOIN dw.dim_time t USING (time_key)
        JOIN dw.dim_campus_modality cm USING (campus_modality_key)
        GROUP BY 1, 2, 3
    """)
    assert cube == facts and len(cube) > 0


def test_performance_slice_module_period_campus(dw):
    cube = _rows(dw, """
        SELECT module_code, period_code, campus_code, failed FROM olap.cube_performance
        WHERE grouping_id = :g
    """, g=PERFORMANCE_MODULE_PERIOD_CAMPUS)
    facts = _rows(dw, """
        SELECT m.module_code, t.period_code, cm.campus_code, sum(f.is_failed::int)
        FROM mart_performance.fact_performance f
        JOIN dw.dim_module m USING (module_key)
        JOIN dw.dim_time t USING (time_key)
        JOIN dw.dim_campus_modality cm USING (campus_modality_key)
        GROUP BY 1, 2, 3
    """)
    assert cube == facts and len(cube) > 0


def test_modules_never_appear_without_their_career(dw):
    orphans = _scalar(dw, """
        SELECT count(*) FROM olap.cube_performance WHERE module_code IS NOT NULL AND career_code IS NULL
    """)
    assert orphans == 0
    careers = _scalar(dw, "SELECT count(*) FROM olap.cube_performance WHERE grouping_id = :g",
                      g=PERFORMANCE_CAREER_ONLY)
    assert careers == 6


def test_cube_is_readable_by_dw_reader(dw):
    reader_url = dw.url.set(username="dw_reader", password=os.environ["DW_READER_PASSWORD"])
    reader = connect(reader_url.render_as_string(hide_password=False))
    assert _scalar(reader, "SELECT count(*) FROM olap.cube_enrollment") > 0
