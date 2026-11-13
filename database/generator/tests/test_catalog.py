from collections import Counter

from catalog import CAMPUSES, CAREERS, MODULES, OFFERINGS, PERIODS


def test_codes_are_unique():
    for items in (CAMPUSES, CAREERS, MODULES, PERIODS):
        codes = [item["code"] for item in items]
        assert len(codes) == len(set(codes))


def test_each_career_covers_its_duration():
    for career in CAREERS:
        modules = [m for m in MODULES if m["career_code"] == career["code"]]
        cycles = Counter(m["curriculum_cycle"] for m in modules)
        assert sorted(cycles) == list(range(1, career["duration_cycles"] + 1))
        assert all(count >= 4 for count in cycles.values())


def test_each_career_has_two_or_three_bottlenecks():
    for career in CAREERS:
        bottlenecks = [m for m in MODULES if m["career_code"] == career["code"] and m["is_bottleneck"]]
        assert 2 <= len(bottlenecks) <= 3


def test_offerings_reference_existing_catalog():
    career_codes = {c["code"] for c in CAREERS}
    campus_codes = {c["code"] for c in CAMPUSES}
    keys = set()
    for offering in OFFERINGS:
        assert offering["career_code"] in career_codes
        assert offering["campus_code"] in campus_codes
        keys.add((offering["career_code"], offering["campus_code"], offering["modality"], offering["shift"]))
    assert len(keys) == len(OFFERINGS)


def test_fourteen_consecutive_periods():
    assert len(PERIODS) == 14
    assert [p["sequence"] for p in PERIODS] == list(range(1, 15))
    assert PERIODS[0]["code"] == "2020-I" and PERIODS[-1]["code"] == "2026-II"
