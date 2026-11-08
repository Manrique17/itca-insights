import pytest

from itca_etl.config import load_settings
from itca_etl.db import connect
from itca_etl.extract import extract_historical, extract_oltp
from itca_etl.transform import clean_historical, flag_dropouts, unify


@pytest.fixture(scope="module")
def data():
    settings = load_settings()
    oltp = extract_oltp(connect(settings.oltp_url))
    clean, rejected = clean_historical(extract_historical(settings.csv_path))
    return oltp, flag_dropouts(unify(oltp, clean)), rejected


def test_every_generated_student_is_unified(data):
    _, unified, _ = data
    assert len(unified.students) == 1500
    assert unified.enrollments.duplicated(["student_code", "period_code"]).sum() == 0
    assert unified.module_records.duplicated(["student_code", "period_code", "module_code"]).sum() == 0


def test_outcomes_match_oltp_status(data):
    oltp, unified, _ = data
    status = oltp.students.set_index("student_code")["status"]
    outcome = unified.students.set_index("student_code")["outcome"]
    assert (outcome[status[status == "dropped_out"].index] == "dropped_out").all()
    assert (outcome[status[status == "graduated"].index] == "graduated").all()
    assert (outcome[status[status == "active"].index] == "active").all()


def test_dirty_rows_are_reported(data):
    _, _, rejected = data
    assert len(rejected) > 0
    assert set(rejected["reason"]) <= {"grade_out_of_range", "missing_grade"}
