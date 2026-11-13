import random
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

from catalog import (
    CURRENT_PERIOD,
    FIRST_NAMES,
    LAST_NAMES,
    MODULES,
    OFFERINGS,
    PERIODS,
    REGIONS,
    WITHDRAWAL_REASONS,
)

PASSING_GRADE = 6.0
FULL_LOAD = 5
REDUCED_LOAD_SHARE = 0.25
MID_PERIOD_WITHDRAWAL = 0.03
BASE_DROPOUT_HAZARD = 0.04
STOP_OUT_SHARE = 0.30
SECOND_CYCLE_ADMISSION_SHARE = 0.35
ADMISSION_DIP = {("SMI", "2024-II"): 0.55}
MALE_SHARE = {"TDS": 0.70, "IDS": 0.70, "THC": 0.75, "TIE": 0.85, "TIC": 0.80, "IMT": 0.85}

REGULAR_GRADE = (7.6, 1.3)
BOTTLENECK_GRADE = (6.5, 1.6)
ABILITY_SD = 0.8


@dataclass
class Dataset:
    students: list = field(default_factory=list)
    enrollments: list = field(default_factory=list)
    student_modules: list = field(default_factory=list)


def _curriculum(career_code):
    modules = [m for m in MODULES if m["career_code"] == career_code]
    return sorted(modules, key=lambda m: (m["curriculum_cycle"], m["code"]))


CURRICULA = {code: _curriculum(code) for code in {m["career_code"] for m in MODULES}}


def _plan_admissions(rng, num_students):
    slots, weights = [], []
    for period_index, period in enumerate(PERIODS):
        period_weight = SECOND_CYCLE_ADMISSION_SHARE if period["cycle_number"] == 2 else 1 - SECOND_CYCLE_ADMISSION_SHARE
        for offering in OFFERINGS:
            dip = ADMISSION_DIP.get((offering["campus_code"], period["code"]), 1.0)
            slots.append((period_index, offering))
            weights.append(period_weight * offering["weight"] * dip)
    picks = rng.choices(range(len(slots)), weights=weights, k=num_students)
    return sorted((slots[i] for i in picks), key=lambda s: (s[0], OFFERINGS.index(s[1])))


def _new_student(rng, code_counters, period, offering):
    year = period["year"]
    code_counters[year] += 1
    gender = "M" if rng.random() < MALE_SHARE[offering["career_code"]] else "F"
    department = rng.choice(sorted(REGIONS[offering["campus_code"]]))
    age = min(35.0, 17.5 + abs(rng.gauss(0, 2.5)))
    birth_date = period["start_date"] - timedelta(days=int(age * 365.25))
    return {
        "student_code": f"{code_counters[year]:04d}{year % 100:02d}",
        "first_name": rng.choice(FIRST_NAMES[gender]),
        "last_name": f"{rng.choice(LAST_NAMES)} {rng.choice(LAST_NAMES)}",
        "gender": gender,
        "birth_date": birth_date,
        "department": department,
        "municipality": rng.choice(REGIONS[offering["campus_code"]][department]),
        "career_code": offering["career_code"],
        "campus_code": offering["campus_code"],
        "modality": offering["modality"],
        "shift": offering["shift"],
        "admission_period": period["code"],
        "status": "active",
    }


def _grade(rng, module, ability):
    mean, sd = BOTTLENECK_GRADE if module["is_bottleneck"] else REGULAR_GRADE
    return round(min(10.0, max(0.0, rng.gauss(mean + ability, sd))), 1)


def _dropout_hazard(student, early_failure, failed_now, withdrawn):
    hazard = BASE_DROPOUT_HAZARD
    if student["shift"] in ("evening", "weekend"):
        hazard *= 1.8
    if early_failure:
        hazard *= 3.0
    if failed_now >= 2:
        hazard *= 1.5
    if withdrawn:
        hazard *= 2.0
    return hazard


def _simulate_trajectory(rng, student, admission_index, dataset):
    ability = rng.gauss(0, ABILITY_SD)
    reduced_load = rng.random() < REDUCED_LOAD_SHARE
    curriculum = CURRICULA[student["career_code"]]
    passed, attempts = set(), defaultdict(int)
    early_failure = None
    reinstatement = False
    last_index = len(PERIODS) - 1
    index = admission_index

    while index <= last_index:
        period = PERIODS[index]
        last_enrolled = index
        in_progress = period["code"] == CURRENT_PERIOD
        withdrawn = not in_progress and rng.random() < MID_PERIOD_WITHDRAWAL
        load = rng.randint(2, 3) if reduced_load else FULL_LOAD
        taken = [m for m in curriculum if m["code"] not in passed][:load]

        enrollment_date = period["start_date"] - timedelta(days=rng.randint(3, 20))
        withdrawal_date = None
        if withdrawn:
            withdrawal_date = period["start_date"] + timedelta(days=rng.randint(20, 100))
        dataset.enrollments.append({
            "student_code": student["student_code"],
            "period_code": period["code"],
            "campus_code": student["campus_code"],
            "modality": student["modality"],
            "shift": student["shift"],
            "enrollment_date": enrollment_date,
            "status": "enrolled" if in_progress else ("withdrawn" if withdrawn else "completed"),
            "is_reinstatement": reinstatement,
            "withdrawal_date": withdrawal_date,
            "withdrawal_reason": rng.choice(WITHDRAWAL_REASONS) if withdrawn else None,
        })
        reinstatement = False

        failed_now = 0
        for module in taken:
            attempts[module["code"]] += 1
            if in_progress or withdrawn:
                grade, status = None, "in_progress" if in_progress else "withdrawn"
            else:
                grade = _grade(rng, module, ability)
                status = "passed" if grade >= PASSING_GRADE else "failed"
            if status == "passed":
                passed.add(module["code"])
            failed_now += status == "failed"
            dataset.student_modules.append({
                "student_code": student["student_code"],
                "period_code": period["code"],
                "module_code": module["code"],
                "final_grade": grade,
                "status": status,
                "attempt_number": attempts[module["code"]],
            })

        if early_failure is None:
            early_failure = failed_now >= 2

        if len(passed) == len(curriculum):
            student["status"] = "graduated"
            return
        if in_progress:
            return

        if rng.random() < _dropout_hazard(student, early_failure, failed_now, withdrawn):
            if rng.random() < STOP_OUT_SHARE:
                index += 1 + rng.choice((1, 2))
                reinstatement = True
                continue
            break
        index += 1

    # Dropout is only confirmed after two consecutive cycles without enrollment.
    student["status"] = "dropped_out" if last_enrolled <= last_index - 2 else "withdrawn"


def simulate(seed, num_students):
    rng = random.Random(seed)
    dataset = Dataset()
    code_counters = defaultdict(int)
    for admission_index, offering in _plan_admissions(rng, num_students):
        student = _new_student(rng, code_counters, PERIODS[admission_index], offering)
        dataset.students.append(student)
        _simulate_trajectory(rng, student, admission_index, dataset)
    return dataset
