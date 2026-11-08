import pandas as pd

OFFERING_KEYS = ["career_code", "campus_code", "modality", "shift"]


def cohort_dropout_rate(students):
    grouped = students.groupby(["admission_period", "career_code", "campus_code"])["outcome"]
    result = pd.DataFrame({
        "cohort_size": grouped.size(),
        "dropouts": grouped.apply(lambda s: (s == "dropped_out").sum()),
        "graduates": grouped.apply(lambda s: (s == "graduated").sum()),
        "active": grouped.apply(lambda s: (s == "active").sum()),
    }).reset_index()
    result["dropout_rate"] = result["dropouts"] / result["cohort_size"]
    return result.rename(columns={"admission_period": "cohort_period_code"})


def module_failure_rate(records):
    graded = records[records["status"].isin(("passed", "failed"))]
    grouped = graded.groupby(["module_code", "period_code", "career_code"])["status"]
    result = pd.DataFrame({
        "graded": grouped.size(),
        "failed": grouped.apply(lambda s: (s == "failed").sum()),
    }).reset_index()
    result["failure_rate"] = result["failed"] / result["graded"]
    return result


def enrollment_variation(enrollments):
    counts = (enrollments.groupby(OFFERING_KEYS + ["period_code", "sequence"])["student_code"]
              .nunique().rename("enrolled").reset_index()
              .sort_values(OFFERING_KEYS + ["sequence"]))
    previous = counts.groupby(OFFERING_KEYS)["enrolled"].shift(1)
    previous_sequence = counts.groupby(OFFERING_KEYS)["sequence"].shift(1)
    # Only compare against the immediately preceding cycle; gaps yield no variation.
    previous = previous.where(previous_sequence == counts["sequence"] - 1)
    counts["previous_enrolled"] = previous
    counts["variation_rate"] = (counts["enrolled"] - previous) / previous
    return counts.drop(columns="sequence").reset_index(drop=True)
