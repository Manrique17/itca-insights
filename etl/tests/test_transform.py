from datetime import date

import pandas as pd
import pytest

from itca_etl.extract import HISTORICAL_COLUMNS, OltpData
from itca_etl.transform import age_band, clean_historical, flag_dropouts, pseudonymize, unify

PERIODS = pd.DataFrame({
    "period_code": ["2022-I", "2022-II", "2023-I", "2023-II", "2024-I"],
    "year": [2022, 2022, 2023, 2023, 2024],
    "cycle_number": [1, 2, 1, 2, 1],
    "sequence": [1, 2, 3, 4, 5],
    "start_date": [date(2022, 1, 16), date(2022, 7, 15), date(2023, 1, 16), date(2023, 7, 15), date(2024, 1, 16)],
    "end_date": [date(2022, 6, 30), date(2022, 12, 15), date(2023, 6, 30), date(2023, 12, 15), date(2024, 6, 30)],
})
MODULES = pd.DataFrame({
    "module_code": ["M1", "M2"], "name": ["Uno", "Dos"], "credits": [4, 4],
    "curriculum_cycle": [1, 1], "career_code": ["TDS", "TDS"],
})


def _csv_row(**overrides):
    row = {
        "student_code": "000122", "first_name": "Ana", "last_name": "Pérez", "gender": "F",
        "birth_date": "2004-01-01", "department": "La Libertad", "career_code": "TDS", "campus_code": "STE",
        "modality": "in_person", "shift": "morning", "admission_period": "2022-I", "period_code": "2022-I",
        "module_code": "M1", "final_grade": "7.0", "module_status": "passed", "enrollment_status": "completed",
    }
    row.update(overrides)
    return row


def _oltp(students=None, enrollments=None, student_modules=None):
    empty = pd.DataFrame()
    return OltpData(
        campuses=empty, careers=empty, offerings=empty, periods=PERIODS, modules=MODULES,
        students=students if students is not None else pd.DataFrame(columns=[
            "student_code", "gender", "birth_date", "department", "status", "career_code", "admission_period"]),
        enrollments=enrollments if enrollments is not None else pd.DataFrame(columns=[
            "student_code", "period_code", "career_code", "campus_code", "modality", "shift", "status",
            "is_reinstatement"]),
        student_modules=student_modules if student_modules is not None else pd.DataFrame(columns=[
            "student_code", "period_code", "module_code", "final_grade", "status", "attempt_number"]),
    )


def test_clean_normalizes_text_and_drops_duplicates():
    raw = pd.DataFrame([
        _csv_row(),
        _csv_row(career_code=" tds ", campus_code="ste", department="la libertad", modality=" In_Person "),
        _csv_row(module_code="M2", final_grade="8.0"),
    ], columns=HISTORICAL_COLUMNS)
    clean, rejected = clean_historical(raw)
    assert len(clean) == 2
    assert set(clean["career_code"]) == {"TDS"} and set(clean["campus_code"]) == {"STE"}
    assert set(clean["department"]) == {"La Libertad"} and set(clean["modality"]) == {"in_person"}
    assert rejected.empty


def test_clean_rejects_invalid_grades():
    raw = pd.DataFrame([
        _csv_row(final_grade="11.5"),
        _csv_row(module_code="M2", final_grade=""),
        _csv_row(period_code="2022-II", final_grade="-1.0", module_status="failed"),
        _csv_row(period_code="2022-II", module_code="M2", final_grade="", module_status="withdrawn"),
    ], columns=HISTORICAL_COLUMNS)
    clean, rejected = clean_historical(raw)
    assert len(rejected) == 3
    assert set(rejected["reason"]) == {"grade_out_of_range", "missing_grade"}
    # Status is kept so trajectories stay complete; only the grade is quarantined.
    assert len(clean) == 4
    assert clean["final_grade"].isna().sum() == 4
    assert clean["grade_valid"].sum() == 0


def test_unify_prefers_oltp():
    clean, _ = clean_historical(pd.DataFrame([_csv_row(department="San Salvador")], columns=HISTORICAL_COLUMNS))
    oltp = _oltp(
        students=pd.DataFrame([{"student_code": "000122", "gender": "F", "birth_date": date(2004, 1, 1),
                                "department": "La Libertad", "status": "active", "career_code": "TDS",
                                "admission_period": "2022-I"}]),
        enrollments=pd.DataFrame([{"student_code": "000122", "period_code": "2023-I", "career_code": "TDS",
                                   "campus_code": "STE", "modality": "in_person", "shift": "morning",
                                   "status": "completed", "is_reinstatement": True}]),
    )
    unified = unify(oltp, clean)
    assert len(unified.students) == 1
    assert unified.students.iloc[0]["department"] == "La Libertad"
    assert list(unified.enrollments.sort_values("sequence")["period_code"]) == ["2022-I", "2023-I"]


def test_unify_derives_attempts_and_reinstatements_for_history():
    raw = pd.DataFrame([
        _csv_row(final_grade="4.0", module_status="failed"),
        _csv_row(period_code="2023-II", final_grade="7.0"),
    ], columns=HISTORICAL_COLUMNS)
    clean, _ = clean_historical(raw)
    unified = unify(_oltp(), clean)
    records = unified.module_records.sort_values("sequence")
    assert list(records["attempt_number"]) == [1, 2]
    enrollments = unified.enrollments.sort_values("sequence")
    assert list(enrollments["is_reinstatement"]) == [False, True]


def test_flag_dropouts():
    rows = [
        _csv_row(student_code="000122", module_code="M1"), _csv_row(student_code="000122", module_code="M2"),
        _csv_row(student_code="000222", final_grade="4.0", module_status="failed"),
        _csv_row(student_code="000322", period_code="2023-II", final_grade="4.0", module_status="failed"),
        _csv_row(student_code="000422", period_code="2024-I", final_grade="", module_status="in_progress"),
    ]
    clean, _ = clean_historical(pd.DataFrame(rows, columns=HISTORICAL_COLUMNS))
    flagged = flag_dropouts(unify(_oltp(), clean))
    outcome = flagged.students.set_index("student_code")["outcome"].to_dict()
    assert outcome == {"000122": "graduated", "000222": "dropped_out", "000322": "undetermined", "000422": "active"}
    points = flagged.enrollments[flagged.enrollments["is_dropout_point"]]
    assert list(points["student_code"]) == ["000222"]


def test_pseudonymize_is_stable_and_salted():
    assert pseudonymize("030922", "salt") == pseudonymize("030922", "salt")
    assert pseudonymize("030922", "salt") != pseudonymize("030922", "other")
    assert len(pseudonymize("030922", "salt")) == 64


@pytest.mark.parametrize("birth,expected", [
    (date(2006, 6, 1), "<18"), (date(2004, 1, 1), "18-20"), (date(2000, 1, 1), "21-24"),
    (date(1996, 1, 1), "25-29"), (date(1980, 1, 1), "30+"),
])
def test_age_band(birth, expected):
    assert age_band(birth, date(2024, 1, 16)) == expected
