import math

import pandas as pd

RETAINED_OUTCOMES = ("graduated", "active")
RISKY_SHIFTS = ("evening", "weekend")

BOTTLENECK_MIN_FAILURE_RATE = 0.30
BOTTLENECK_MIN_LIFT = 1.2

# Risk rules: (code, segment, predicate over a student's feature row). Highest segment wins.
RISK_RULES = [
    ("R1_EARLY_FAILURE", "high", lambda f: f.early_failures >= 2),
    ("R2_ACCUMULATED_FAILURE", "high", lambda f: f.failed_modules >= 4 and f.avg_grade < 6.5),
    ("R3_WITHDRAWAL_WITH_FAILURES", "high", lambda f: f.withdrawals >= 1 and f.failed_first_two >= 2),
    ("R4_SINGLE_EARLY_FAILURE", "medium", lambda f: f.early_failures == 1),
    ("R5_LOW_AVERAGE", "medium", lambda f: f.avg_grade < 7.0),
    ("R6_RISKY_SHIFT_WITH_FAILURES", "medium", lambda f: f.shift in RISKY_SHIFTS and f.failed_modules >= 2),
]
SEGMENT_RANK = {"low": 0, "medium": 1, "high": 2}


def _first_periods(records, count):
    order = records[["student_code", "sequence"]].drop_duplicates().sort_values(["student_code", "sequence"])
    order["rank"] = order.groupby("student_code").cumcount() + 1
    return order[order["rank"] <= count][["student_code", "sequence"]]


def _failures_in_first(records, count):
    failed = records[records["status"] == "failed"].merge(_first_periods(records, count),
                                                          on=["student_code", "sequence"])
    return failed.groupby("student_code").size()


def student_features(unified):
    records = unified.module_records
    valid = records[records["grade_valid"]]
    features = unified.students[["student_code", "career_code", "campus_code", "modality", "shift",
                                 "outcome"]].copy()
    code = features["student_code"]
    features["early_failures"] = code.map(_failures_in_first(records, 1)).fillna(0).astype(int)
    features["failed_first_two"] = code.map(_failures_in_first(records, 2)).fillna(0).astype(int)
    features["failed_modules"] = code.map(records[records["status"] == "failed"]
                                          .groupby("student_code").size()).fillna(0).astype(int)
    features["withdrawals"] = code.map(unified.enrollments[unified.enrollments["status"] == "withdrawn"]
                                       .groupby("student_code").size()).fillna(0).astype(int)
    features["avg_grade"] = code.map(valid.groupby("student_code")["final_grade"].mean()).round(2)
    features["last_sequence"] = code.map(unified.enrollments.groupby("student_code")["sequence"].max())
    return features


def risk_segments(features):
    segments, triggered = [], []
    for row in features.itertuples(index=False):
        hits = [(code, segment) for code, segment, rule in RISK_RULES
                if not (pd.isna(row.avg_grade) and "AVERAGE" in code) and rule(row)]
        segments.append(max((s for _, s in hits), key=SEGMENT_RANK.get, default="low"))
        triggered.append(",".join(code for code, _ in hits))
    return features.assign(risk_segment=segments, rules_triggered=triggered)


def _contingency(group):
    determinable = group[group["outcome"].isin(RETAINED_OUTCOMES + ("dropped_out",))]
    early = determinable["early_failures"] >= 2
    dropout = determinable["outcome"] == "dropped_out"
    a, b = int((early & dropout).sum()), int((early & ~dropout).sum())
    c, d = int((~early & dropout).sum()), int((~early & ~dropout).sum())
    n = a + b + c + d
    denominator = math.sqrt((a + b) * (c + d) * (a + c) * (b + d))
    rate_early = a / (a + b) if a + b else None
    rate_rest = c / (c + d) if c + d else None
    rate_all = (a + c) / n if n else None
    return {
        "students": n, "early_dropouts": a, "early_retained": b, "rest_dropouts": c, "rest_retained": d,
        "dropout_rate_early": rate_early, "dropout_rate_rest": rate_rest,
        "phi": (a * d - b * c) / denominator if denominator else None,
        "lift": rate_early / rate_all if rate_early is not None and rate_all else None,
        "relative_risk": rate_early / rate_rest if rate_early is not None and rate_rest else None,
    }


def early_failure_correlation(features):
    rows = [{"career_code": None, **_contingency(features)}]
    for career, group in features.groupby("career_code"):
        rows.append({"career_code": career, **_contingency(group)})
    return pd.DataFrame(rows)


def bottleneck_severity(failure_rate, lift):
    return "high" if failure_rate >= 0.40 and lift >= 1.5 else "medium"


def bottleneck_modules(unified, min_failure_rate=BOTTLENECK_MIN_FAILURE_RATE, min_lift=BOTTLENECK_MIN_LIFT):
    records = unified.module_records
    graded = records[records["status"].isin(("passed", "failed"))]
    outcome = unified.students.set_index("student_code")["outcome"]
    determinable = outcome[outcome.isin(RETAINED_OUTCOMES + ("dropped_out",))]
    career_of = unified.students.set_index("student_code")["career_code"]
    career_dropout = (determinable == "dropped_out").groupby(career_of[determinable.index]).mean()

    rows = []
    for (module, career), group in graded.groupby(["module_code", "career_code"]):
        failers = pd.Index(group.loc[group["status"] == "failed", "student_code"].unique())
        failers_determinable = failers.intersection(determinable.index)
        after = (determinable[failers_determinable] == "dropped_out").mean() if len(failers_determinable) else 0.0
        baseline = career_dropout.get(career, 0.0)
        failure_rate = (group["status"] == "failed").mean()
        lift = after / baseline if baseline else 0.0
        is_bottleneck = failure_rate >= min_failure_rate and lift >= min_lift
        rows.append({
            "module_code": module, "career_code": career, "graded": len(group),
            "failure_rate": failure_rate, "students_failed": len(failers),
            "dropout_after_failure_rate": after, "career_dropout_rate": baseline, "dropout_lift": lift,
            "is_bottleneck": is_bottleneck,
            "severity": bottleneck_severity(failure_rate, lift) if is_bottleneck else None,
        })
    return pd.DataFrame(rows)
