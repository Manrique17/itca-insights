import csv
import random

from simulation import simulate
from writers import CSV_COLUMNS, write_historical_csv


def _rows(tmp_path):
    path = tmp_path / "historical.csv"
    count = write_historical_csv(path, simulate(seed=2026, num_students=600), random.Random(1))
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return count, rows


def test_csv_only_contains_historical_periods(tmp_path):
    count, rows = _rows(tmp_path)
    assert count == len(rows) > 0
    assert list(rows[0].keys()) == CSV_COLUMNS
    assert {int(r["period_code"].strip()[:4]) for r in rows} <= {2020, 2021, 2022}


def test_csv_dirty(tmp_path):
    _, rows = _rows(tmp_path)
    keys = [tuple(r.values()) for r in rows]
    assert len(keys) > len(set(keys)), "expected duplicated rows"

    grades = [float(r["final_grade"]) for r in rows if r["final_grade"].strip()]
    assert any(g < 0 or g > 10 for g in grades), "expected out-of-range grades"

    graded_without_grade = [r for r in rows if r["module_status"].strip().lower() in ("passed", "failed")
                            and not r["final_grade"].strip()]
    assert graded_without_grade, "expected missing grades on graded rows"

    assert any(r["career_code"] != r["career_code"].strip().upper() for r in rows), "expected inconsistent casing"
