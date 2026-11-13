import math

import pandas as pd
import pytest

from itca_etl.mining import bottleneck_modules, early_failure_correlation, risk_segments, student_features
from itca_etl.transform import UnifiedData


def _unified():
    # s1: early failer who drops out; s2: clean graduate; s3: active with one early failure;
    # s4: accumulated failures and low average; s5: early failer who stays active.
    students = pd.DataFrame({
        "student_code": ["s1", "s2", "s3", "s4", "s5"],
        "career_code": ["TDS"] * 5,
        "campus_code": ["STE"] * 5,
        "modality": ["in_person"] * 5,
        "shift": ["evening", "morning", "morning", "morning", "morning"],
        "outcome": ["dropped_out", "graduated", "active", "active", "active"],
    })
    rows = [
        ("s1", "P1", 1, "M1", "failed", 4.0), ("s1", "P1", 1, "M2", "failed", 5.0),
        ("s2", "P1", 1, "M1", "passed", 9.0), ("s2", "P1", 1, "M2", "passed", 9.0),
        ("s3", "P1", 1, "M1", "failed", 5.0), ("s3", "P1", 1, "M2", "passed", 8.0),
        ("s4", "P1", 1, "M1", "failed", 5.5), ("s4", "P1", 1, "M2", "passed", 6.0),
        ("s4", "P2", 2, "M1", "failed", 5.0), ("s4", "P2", 2, "M3", "failed", 4.0),
        ("s4", "P3", 3, "M1", "failed", 5.0), ("s4", "P3", 3, "M3", "passed", 6.5),
        ("s5", "P1", 1, "M1", "failed", 3.0), ("s5", "P1", 1, "M2", "failed", 4.0),
    ]
    records = pd.DataFrame(rows, columns=["student_code", "period_code", "sequence", "module_code", "status",
                                          "final_grade"])
    records["career_code"] = "TDS"
    records["grade_valid"] = True
    enrollments = (records[["student_code", "period_code", "sequence"]].drop_duplicates()
                   .assign(status="completed"))
    enrollments.loc[(enrollments["student_code"] == "s4") & (enrollments["period_code"] == "P2"),
                    "status"] = "withdrawn"
    return UnifiedData(students, enrollments, records, pd.DataFrame(), pd.DataFrame())


def test_student_features():
    features = student_features(_unified()).set_index("student_code")
    assert features.loc["s1", "early_failures"] == 2
    assert features.loc["s4", "failed_modules"] == 4
    assert features.loc["s4", "withdrawals"] == 1
    assert features.loc["s2", "avg_grade"] == 9.0


def test_risk_segments_apply_rules():
    segments = risk_segments(student_features(_unified())).set_index("student_code")
    assert segments.loc["s1", "risk_segment"] == "high"
    assert "R1_EARLY_FAILURE" in segments.loc["s1", "rules_triggered"]
    assert segments.loc["s2", "risk_segment"] == "low"
    assert segments.loc["s2", "rules_triggered"] == ""
    assert segments.loc["s3", "risk_segment"] == "medium"
    assert segments.loc["s4", "risk_segment"] == "high"
    assert "R2_ACCUMULATED_FAILURE" in segments.loc["s4", "rules_triggered"]


def test_early_failure_correlation():
    result = early_failure_correlation(student_features(_unified()))
    overall = result[result["career_code"].isna()].iloc[0]
    # early failers: s1 (dropout), s5 (retained); rest: s2, s3, s4 (all retained)
    assert (overall["early_dropouts"], overall["early_retained"]) == (1, 1)
    assert (overall["rest_dropouts"], overall["rest_retained"]) == (0, 3)
    assert overall["dropout_rate_early"] == 0.5 and overall["dropout_rate_rest"] == 0.0
    assert math.isclose(overall["phi"], 1 * 3 / math.sqrt(2 * 3 * 1 * 4))
    assert math.isclose(overall["lift"], 0.5 / 0.2)
    assert len(result) == 2


def test_bottleneck_modules():
    result = bottleneck_modules(_unified(), min_failure_rate=0.5, min_lift=1.2).set_index("module_code")
    assert math.isclose(result.loc["M1", "failure_rate"], 6 / 7)
    assert result.loc["M1", "students_failed"] == 4
    assert result.loc["M1", "dropout_after_failure_rate"] == 0.25
    assert math.isclose(result.loc["M1", "dropout_lift"], 0.25 / 0.2)
    assert bool(result.loc["M1", "is_bottleneck"])
    assert not bool(result.loc["M3", "is_bottleneck"])


@pytest.mark.parametrize("rate,lift,expected", [(0.45, 1.6, "high"), (0.35, 1.3, "medium")])
def test_bottleneck_severity(rate, lift, expected):
    from itca_etl.mining import bottleneck_severity
    assert bottleneck_severity(rate, lift) == expected
