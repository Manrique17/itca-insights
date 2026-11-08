import math

import pandas as pd

from itca_etl.indicators import cohort_dropout_rate, enrollment_variation, module_failure_rate


def test_cohort_dropout_rate():
    students = pd.DataFrame({
        "student_code": ["a", "b", "c", "d"],
        "admission_period": ["2023-I"] * 4,
        "career_code": ["TDS"] * 4,
        "campus_code": ["STE"] * 4,
        "modality": ["in_person"] * 4,
        "shift": ["morning"] * 4,
        "outcome": ["dropped_out", "graduated", "active", "undetermined"],
    })
    result = cohort_dropout_rate(students).iloc[0]
    assert result["cohort_size"] == 4
    assert result["dropouts"] == 1 and result["graduates"] == 1
    assert result["dropout_rate"] == 0.25


def test_module_failure_rate_ignores_ungraded():
    records = pd.DataFrame({
        "module_code": ["M1"] * 5,
        "period_code": ["2023-I"] * 5,
        "career_code": ["TDS"] * 5,
        "status": ["passed", "failed", "failed", "withdrawn", "in_progress"],
    })
    result = module_failure_rate(records).iloc[0]
    assert result["graded"] == 3 and result["failed"] == 2
    assert math.isclose(result["failure_rate"], 2 / 3)


def test_enrollment_variation_first_period_is_null():
    enrollments = pd.DataFrame({
        "student_code": ["a", "b", "a", "b", "c", "a"],
        "period_code": ["2023-I", "2023-I", "2023-II", "2023-II", "2023-II", "2024-I"],
        "sequence": [1, 1, 2, 2, 2, 3],
        "career_code": ["TDS"] * 6,
        "campus_code": ["STE"] * 6,
        "modality": ["in_person"] * 6,
        "shift": ["morning"] * 6,
    })
    result = enrollment_variation(enrollments).set_index("period_code")
    assert list(result["enrolled"]) == [2, 3, 1]
    assert pd.isna(result.loc["2023-I", "variation_rate"])
    assert math.isclose(result.loc["2023-II", "variation_rate"], 0.5)
    assert math.isclose(result.loc["2024-I", "variation_rate"], -2 / 3)
