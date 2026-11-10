from pathlib import Path

import pandas as pd
from sqlalchemy import text

from itca_etl.transform import age_band, pseudonymize

SQL_DIR = Path(__file__).parent / "sql"
OLTP_FIRST_YEAR = 2023
CAMPUS_MODALITY = ["campus_code", "modality", "shift"]
CUBE_VIEWS = ["olap.cube_enrollment", "olap.cube_performance"]

TRUNCATE_ORDER = [
    "mining.student_risk_segment", "mining.early_failure_correlation", "mining.bottleneck_module",
    "olap.ind_cohort_dropout", "olap.ind_module_failure", "olap.ind_enrollment_variation",
    "mart_enrollment.fact_enrollment", "mart_performance.fact_performance",
    "dw.dim_student", "dw.dim_time", "dw.dim_career", "dw.dim_campus_modality", "dw.dim_module",
]


def run_sql_file(conn, name):
    conn.exec_driver_sql((SQL_DIR / name).read_text(encoding="utf-8"))


def _append(conn, df, table):
    schema, name = table.split(".")
    df.to_sql(name, conn, schema=schema, if_exists="append", index=False, method="multi", chunksize=1000)
    return len(df)


def _key_map(conn, table, key, *columns):
    cols = ", ".join(columns)
    rows = conn.execute(text(f"SELECT {cols}, {key} FROM {table}")).all()
    if len(columns) == 1:
        return {row[0]: row[1] for row in rows}
    return {tuple(row[:-1]): row[-1] for row in rows}


def _dimension_frames(oltp, unified, salt):
    periods = oltp.periods
    start_of = periods.set_index("period_code")["start_date"]
    students = unified.students

    return {
        "dw.dim_time": periods.assign(is_historical=periods["year"] < OLTP_FIRST_YEAR)
                              [["period_code", "year", "cycle_number", "sequence", "is_historical"]],
        "dw.dim_student": pd.DataFrame({
            "pseudo_id": students["student_code"].map(lambda code: pseudonymize(code, salt)),
            "cohort_period_code": students["admission_period"],
            "gender": students["gender"],
            "age_band": [age_band(birth, start_of[cohort])
                         for birth, cohort in zip(students["birth_date"], students["admission_period"])],
            "department": students["department"],
        }),
        "dw.dim_career": oltp.careers[["career_code", "name", "level", "duration_cycles"]],
        "dw.dim_campus_modality": (oltp.offerings[CAMPUS_MODALITY].drop_duplicates()
                                   .merge(oltp.campuses, on="campus_code")
                                   [["campus_code", "campus_name", "city", "modality", "shift"]]),
        "dw.dim_module": oltp.modules[["module_code", "name", "credits", "curriculum_cycle", "career_code"]],
    }


def _keys(conn, unified, salt):
    students = unified.students
    pseudo_to_key = _key_map(conn, "dw.dim_student", "student_key", "pseudo_id")
    return {
        "student": dict(zip(students["student_code"],
                            students["student_code"].map(lambda c: pseudo_to_key[pseudonymize(c, salt)]))),
        "time": _key_map(conn, "dw.dim_time", "time_key", "period_code"),
        "career": _key_map(conn, "dw.dim_career", "career_key", "career_code"),
        "campus_modality": _key_map(conn, "dw.dim_campus_modality", "campus_modality_key", *CAMPUS_MODALITY),
        "module": _key_map(conn, "dw.dim_module", "module_key", "module_code"),
    }


def _campus_modality_keys(df, keys):
    return [keys["campus_modality"][tuple(row)] for row in df[CAMPUS_MODALITY].itertuples(index=False)]


def _fact_enrollment(unified, keys):
    records = unified.module_records
    per_enrollment = records.groupby(["student_code", "period_code"]).agg(
        enrolled_modules=("module_code", "size"),
        passed_modules=("status", lambda s: (s == "passed").sum()),
        failed_modules=("status", lambda s: (s == "failed").sum()),
        avg_grade=("final_grade", "mean"),
    ).reset_index()
    df = unified.enrollments.merge(per_enrollment, on=["student_code", "period_code"], how="left")
    return pd.DataFrame({
        "student_key": df["student_code"].map(keys["student"]),
        "time_key": df["period_code"].map(keys["time"]),
        "career_key": df["career_code"].map(keys["career"]),
        "campus_modality_key": _campus_modality_keys(df, keys),
        "enrolled_modules": df["enrolled_modules"].fillna(0).astype(int),
        "passed_modules": df["passed_modules"].fillna(0).astype(int),
        "failed_modules": df["failed_modules"].fillna(0).astype(int),
        "avg_grade": df["avg_grade"].round(2),
        "is_withdrawn": df["status"] == "withdrawn",
        "is_reinstatement": df["is_reinstatement"],
        "is_dropout_point": df["is_dropout_point"],
    })


def _fact_performance(unified, keys):
    records = unified.module_records[unified.module_records["grade_valid"]]
    df = records.merge(unified.enrollments[["student_code", "period_code"] + CAMPUS_MODALITY],
                       on=["student_code", "period_code"])
    return pd.DataFrame({
        "student_key": df["student_code"].map(keys["student"]),
        "time_key": df["period_code"].map(keys["time"]),
        "career_key": df["career_code"].map(keys["career"]),
        "campus_modality_key": _campus_modality_keys(df, keys),
        "module_key": df["module_code"].map(keys["module"]),
        "final_grade": df["final_grade"],
        "is_passed": df["status"] == "passed",
        "is_failed": df["status"] == "failed",
        "attempt_number": df["attempt_number"],
    })


def _indicator_frames(indicators, keys):
    cohorts = indicators["cohort_dropout"]
    failures = indicators["module_failure"]
    variation = indicators["enrollment_variation"]
    return {
        "olap.ind_cohort_dropout": pd.DataFrame({
            "cohort_time_key": cohorts["cohort_period_code"].map(keys["time"]),
            "career_key": cohorts["career_code"].map(keys["career"]),
            "campus_modality_key": _campus_modality_keys(cohorts, keys),
            "cohort_size": cohorts["cohort_size"],
            "dropouts": cohorts["dropouts"],
            "graduates": cohorts["graduates"],
            "active_students": cohorts["active"],
            "dropout_rate": cohorts["dropout_rate"].round(4),
        }),
        "olap.ind_module_failure": pd.DataFrame({
            "module_key": failures["module_code"].map(keys["module"]),
            "time_key": failures["period_code"].map(keys["time"]),
            "career_key": failures["career_code"].map(keys["career"]),
            "graded": failures["graded"],
            "failed": failures["failed"],
            "failure_rate": failures["failure_rate"].round(4),
        }),
        "olap.ind_enrollment_variation": pd.DataFrame({
            "time_key": variation["period_code"].map(keys["time"]),
            "career_key": variation["career_code"].map(keys["career"]),
            "campus_modality_key": _campus_modality_keys(variation, keys),
            "enrolled": variation["enrolled"],
            "previous_enrolled": variation["previous_enrolled"].astype("Int64"),
            "variation_rate": variation["variation_rate"].round(4),
        }),
    }


def load_facts(conn, unified, keys):
    return {
        "mart_enrollment.fact_enrollment": _append(conn, _fact_enrollment(unified, keys),
                                                   "mart_enrollment.fact_enrollment"),
        "mart_performance.fact_performance": _append(conn, _fact_performance(unified, keys),
                                                     "mart_performance.fact_performance"),
    }


def _mining_frames(oltp, mining, keys):
    period_of_sequence = oltp.periods.set_index("sequence")["period_code"]
    risk = mining["risk"]
    correlation = mining["correlation"]
    bottleneck = mining["bottleneck"]
    return {
        "mining.student_risk_segment": pd.DataFrame({
            "student_key": risk["student_code"].map(keys["student"]),
            "career_key": risk["career_code"].map(keys["career"]),
            "campus_modality_key": _campus_modality_keys(risk, keys),
            "last_time_key": risk["last_sequence"].map(period_of_sequence).map(keys["time"]),
            "outcome": risk["outcome"],
            "early_failures": risk["early_failures"],
            "failed_first_two": risk["failed_first_two"],
            "failed_modules": risk["failed_modules"],
            "withdrawals": risk["withdrawals"],
            "avg_grade": risk["avg_grade"],
            "risk_segment": risk["risk_segment"],
            "rules_triggered": risk["rules_triggered"],
        }),
        "mining.early_failure_correlation": correlation.assign(
            career_key=correlation["career_code"].map(keys["career"]).astype("Int64"),
        ).drop(columns="career_code").round(4),
        "mining.bottleneck_module": bottleneck.assign(
            module_key=bottleneck["module_code"].map(keys["module"]),
            career_key=bottleneck["career_code"].map(keys["career"]),
        ).drop(columns=["module_code", "career_code"]).round(4),
    }


def load_warehouse(engine, oltp, unified, indicators, mining, salt):
    # Truncate-and-reload in a single transaction: a failure leaves the previous load untouched.
    with engine.begin() as conn:
        run_sql_file(conn, "indicators.sql")
        run_sql_file(conn, "mining.sql")
        conn.execute(text(f"TRUNCATE {', '.join(TRUNCATE_ORDER)} RESTART IDENTITY CASCADE"))

        rows = {table: _append(conn, df, table) for table, df in _dimension_frames(oltp, unified, salt).items()}
        keys = _keys(conn, unified, salt)
        rows.update(load_facts(conn, unified, keys))
        rows.update({table: _append(conn, df, table) for table, df in _indicator_frames(indicators, keys).items()})
        rows.update(refresh_cube(conn))
        rows.update({table: _append(conn, df, table) for table, df in _mining_frames(oltp, mining, keys).items()})
    return rows


def refresh_cube(conn):
    run_sql_file(conn, "olap.sql")
    rows = {}
    for view in CUBE_VIEWS:
        conn.execute(text(f"REFRESH MATERIALIZED VIEW {view}"))
        rows[view] = conn.execute(text(f"SELECT count(*) FROM {view}")).scalar_one()
    return rows
