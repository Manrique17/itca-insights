import hashlib
from dataclasses import dataclass

import pandas as pd

PASSING_GRADE = 6.0
GRADED_STATUSES = ("passed", "failed")
STUDENT_COLUMNS = ["student_code", "gender", "birth_date", "department", "career_code", "admission_period"]
ENROLLMENT_COLUMNS = ["student_code", "period_code", "career_code", "campus_code", "modality", "shift",
                      "status", "is_reinstatement"]
MODULE_COLUMNS = ["student_code", "period_code", "module_code", "final_grade", "status", "attempt_number",
                  "grade_valid"]


@dataclass
class UnifiedData:
    students: pd.DataFrame
    enrollments: pd.DataFrame
    module_records: pd.DataFrame
    periods: pd.DataFrame
    modules: pd.DataFrame


def clean_historical(raw):
    df = raw.apply(lambda col: col.str.strip())
    for column in ("career_code", "campus_code"):
        df[column] = df[column].str.upper()
    for column in ("modality", "shift", "module_status", "enrollment_status"):
        df[column] = df[column].str.lower()
    df["department"] = df["department"].str.title()
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset=["student_code", "period_code", "module_code"])

    df["final_grade"] = pd.to_numeric(df["final_grade"], errors="coerce")
    graded = df["module_status"].isin(GRADED_STATUSES)
    missing = graded & df["final_grade"].isna()
    out_of_range = graded & ~df["final_grade"].between(0, 10) & ~missing
    df["grade_valid"] = graded & ~missing & ~out_of_range

    rejected = pd.concat([df[missing].assign(reason="missing_grade"),
                          df[out_of_range].assign(reason="grade_out_of_range")])
    # Invalid grades are quarantined, but the row's status is kept so the student's trajectory stays complete.
    df.loc[~df["grade_valid"], "final_grade"] = float("nan")
    df["birth_date"] = pd.to_datetime(df["birth_date"]).dt.date
    return df.reset_index(drop=True), rejected.reset_index(drop=True)


def _historical_frames(clean, sequence):
    students = clean.drop_duplicates("student_code")[STUDENT_COLUMNS]

    enrollments = (clean.drop_duplicates(["student_code", "period_code"])
                   .rename(columns={"enrollment_status": "status"})
                   .assign(sequence=lambda d: d["period_code"].map(sequence))
                   .sort_values(["student_code", "sequence"]))
    gap = enrollments.groupby("student_code")["sequence"].diff()
    enrollments["is_reinstatement"] = gap.gt(1)

    records = (clean.rename(columns={"module_status": "status"})
               .assign(sequence=lambda d: d["period_code"].map(sequence))
               .sort_values(["student_code", "module_code", "sequence"]))
    records["attempt_number"] = records.groupby(["student_code", "module_code"]).cumcount() + 1
    return students, enrollments[ENROLLMENT_COLUMNS], records[MODULE_COLUMNS]


def _concat(frames):
    non_empty = [frame for frame in frames if not frame.empty]
    return pd.concat(non_empty) if non_empty else frames[0]


def unify(oltp, clean):
    sequence = oltp.periods.set_index("period_code")["sequence"]
    hist_students, hist_enrollments, hist_records = _historical_frames(clean, sequence)

    oltp_records = oltp.student_modules.assign(grade_valid=oltp.student_modules["status"].isin(GRADED_STATUSES))
    students = _concat([oltp.students[STUDENT_COLUMNS], hist_students]).drop_duplicates("student_code")
    enrollments = (_concat([oltp.enrollments[ENROLLMENT_COLUMNS], hist_enrollments])
                   .drop_duplicates(["student_code", "period_code"]))
    records = (_concat([oltp_records[MODULE_COLUMNS], hist_records])
               .drop_duplicates(["student_code", "period_code", "module_code"]))

    enrollments = enrollments.assign(sequence=enrollments["period_code"].map(sequence),
                                     is_reinstatement=enrollments["is_reinstatement"].astype(bool))
    module_career = oltp.modules.set_index("module_code")["career_code"]
    records = records.assign(sequence=records["period_code"].map(sequence),
                             career_code=records["module_code"].map(module_career))

    first_offering = (enrollments.sort_values("sequence").drop_duplicates("student_code")
                      [["student_code", "campus_code", "modality", "shift"]])
    students = students.merge(first_offering, on="student_code", how="left")
    return UnifiedData(students.reset_index(drop=True), enrollments.reset_index(drop=True),
                       records.reset_index(drop=True), oltp.periods, oltp.modules)


def flag_dropouts(unified):
    max_sequence = unified.periods["sequence"].max()
    curriculum_size = unified.modules.groupby("career_code").size()

    passed = (unified.module_records[unified.module_records["status"] == "passed"]
              .groupby("student_code")["module_code"].nunique())
    last_sequence = unified.enrollments.groupby("student_code")["sequence"].max()

    students = unified.students.copy()
    students["last_sequence"] = students["student_code"].map(last_sequence)
    graduated = students["student_code"].map(passed).fillna(0) >= students["career_code"].map(curriculum_size)
    # A dropout is only confirmed after two consecutive cycles without enrollment.
    students["outcome"] = "undetermined"
    students.loc[students["last_sequence"] == max_sequence, "outcome"] = "active"
    students.loc[students["last_sequence"] <= max_sequence - 2, "outcome"] = "dropped_out"
    students.loc[graduated, "outcome"] = "graduated"

    dropouts = students.loc[students["outcome"] == "dropped_out", ["student_code", "last_sequence"]]
    enrollments = unified.enrollments.merge(dropouts, on="student_code", how="left")
    enrollments["is_dropout_point"] = enrollments["sequence"] == enrollments["last_sequence"]
    enrollments = enrollments.drop(columns="last_sequence")

    return UnifiedData(students, enrollments, unified.module_records, unified.periods, unified.modules)


def pseudonymize(student_code, salt):
    return hashlib.sha256(f"{salt}{student_code}".encode("utf-8")).hexdigest()


def age_band(birth_date, reference_date):
    age = reference_date.year - birth_date.year - (
        (reference_date.month, reference_date.day) < (birth_date.month, birth_date.day))
    if age < 18:
        return "<18"
    if age <= 20:
        return "18-20"
    if age <= 24:
        return "21-24"
    if age <= 29:
        return "25-29"
    return "30+"
