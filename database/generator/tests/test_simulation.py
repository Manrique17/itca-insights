from collections import defaultdict

import pytest

from catalog import CURRENT_PERIOD, MODULES, OLTP_FIRST_YEAR, PERIODS
from simulation import simulate

SEQUENCE = {p["code"]: p["sequence"] for p in PERIODS}
BOTTLENECKS = {m["code"] for m in MODULES if m["is_bottleneck"]}


@pytest.fixture(scope="module")
def dataset():
    return simulate(seed=2026, num_students=1500)


def _is_oltp(period_code):
    return int(period_code[:4]) >= OLTP_FIRST_YEAR


def _dropout_rate(students):
    determinable = [s for s in students if s["status"] in ("dropped_out", "graduated", "active")]
    return sum(s["status"] == "dropped_out" for s in determinable) / len(determinable)


def _early_failers(dataset):
    first_period = {}
    for e in dataset.enrollments:
        code = e["student_code"]
        if code not in first_period or SEQUENCE[e["period_code"]] < SEQUENCE[first_period[code]]:
            first_period[code] = e["period_code"]
    failures = defaultdict(int)
    for sm in dataset.student_modules:
        if sm["status"] == "failed" and sm["period_code"] == first_period[sm["student_code"]]:
            failures[sm["student_code"]] += 1
    return {code for code, count in failures.items() if count >= 2}


def test_minimums(dataset):
    assert len(dataset.students) == 1500
    oltp_enrollments = [e for e in dataset.enrollments if _is_oltp(e["period_code"])]
    assert len({e["student_code"] for e in oltp_enrollments}) >= 300
    assert len(oltp_enrollments) >= 2000
    assert len({e["period_code"] for e in oltp_enrollments}) == 8


def test_deterministic():
    assert simulate(seed=2026, num_students=200) == simulate(seed=2026, num_students=200)
    assert simulate(seed=2026, num_students=200) != simulate(seed=7, num_students=200)


def test_bottleneck_failure_rate(dataset):
    graded = [sm for sm in dataset.student_modules if sm["status"] in ("passed", "failed")]
    bottleneck = [sm for sm in graded if sm["module_code"] in BOTTLENECKS]
    regular = [sm for sm in graded if sm["module_code"] not in BOTTLENECKS]
    bottleneck_rate = sum(sm["status"] == "failed" for sm in bottleneck) / len(bottleneck)
    regular_rate = sum(sm["status"] == "failed" for sm in regular) / len(regular)
    assert 0.35 <= bottleneck_rate <= 0.45
    assert regular_rate < 0.20


def test_early_failure_dropout_lift(dataset):
    early = _early_failers(dataset)
    failers = [s for s in dataset.students if s["student_code"] in early]
    others = [s for s in dataset.students if s["student_code"] not in early]
    assert _dropout_rate(failers) >= 2 * _dropout_rate(others)


def test_evening_shift_dropout(dataset):
    risky = [s for s in dataset.students if s["shift"] in ("evening", "weekend")]
    morning = [s for s in dataset.students if s["shift"] == "morning"]
    assert _dropout_rate(risky) > 1.3 * _dropout_rate(morning)


def test_trajectory_consistency(dataset):
    by_student = defaultdict(list)
    for e in dataset.enrollments:
        by_student[e["student_code"]].append(SEQUENCE[e["period_code"]])
    for student in dataset.students:
        sequences = by_student[student["student_code"]]
        assert sequences, "every student enrolls at least once"
        assert len(sequences) == len(set(sequences))
        if student["status"] == "active":
            assert max(sequences) == SEQUENCE[CURRENT_PERIOD]
        if student["status"] == "dropped_out":
            assert max(sequences) <= SEQUENCE[CURRENT_PERIOD] - 2

    seen = defaultdict(list)
    for sm in sorted(dataset.student_modules, key=lambda r: SEQUENCE[r["period_code"]]):
        seen[(sm["student_code"], sm["module_code"])].append(sm)
    for attempts in seen.values():
        assert [a["attempt_number"] for a in attempts] == list(range(1, len(attempts) + 1))
        assert all(a["status"] != "passed" for a in attempts[:-1])


def test_reinstatements_and_withdrawals_exist(dataset):
    assert any(e["is_reinstatement"] for e in dataset.enrollments)
    withdrawn = [e for e in dataset.enrollments if e["status"] == "withdrawn"]
    assert withdrawn and all(e["withdrawal_date"] and e["withdrawal_reason"] for e in withdrawn)


def test_in_progress_period(dataset):
    current = [sm for sm in dataset.student_modules if sm["period_code"] == CURRENT_PERIOD]
    assert current
    assert all(sm["status"] == "in_progress" and sm["final_grade"] is None for sm in current)


def test_offering_volume(dataset):
    counts = defaultdict(int)
    for s in dataset.students:
        counts[(s["career_code"], s["campus_code"], s["modality"], s["shift"])] += 1
    assert min(counts.values()) >= 40


def test_admission_dip(dataset):
    def admissions(campus, period):
        return sum(1 for s in dataset.students if s["campus_code"] == campus and s["admission_period"] == period)

    assert admissions("SMI", "2024-II") < 0.8 * admissions("SMI", "2023-II")
