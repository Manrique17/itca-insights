from dataclasses import dataclass

import pandas as pd

HISTORICAL_COLUMNS = [
    "student_code", "first_name", "last_name", "gender", "birth_date", "department",
    "career_code", "campus_code", "modality", "shift", "admission_period",
    "period_code", "module_code", "final_grade", "module_status", "enrollment_status",
]

_QUERIES = {
    "campuses": "SELECT code AS campus_code, name AS campus_name, city FROM campus",
    "careers": "SELECT code AS career_code, name, level, duration_cycles FROM career",
    "offerings": """
        SELECT c.code AS career_code, k.code AS campus_code, o.modality, o.shift
        FROM career_offering o
        JOIN career c ON c.id = o.career_id
        JOIN campus k ON k.id = o.campus_id
    """,
    "periods": """
        SELECT code AS period_code, year, cycle_number, sequence, start_date, end_date
        FROM academic_period
    """,
    "modules": """
        SELECT m.code AS module_code, m.name, m.credits, m.curriculum_cycle, c.code AS career_code
        FROM module m
        JOIN career c ON c.id = m.career_id
    """,
    "students": """
        SELECT s.student_code, s.gender, s.birth_date, s.department, s.status,
               c.code AS career_code, p.code AS admission_period
        FROM student s
        JOIN career c ON c.id = s.career_id
        JOIN academic_period p ON p.id = s.admission_period_id
    """,
    "enrollments": """
        SELECT s.student_code, p.code AS period_code, c.code AS career_code, k.code AS campus_code,
               o.modality, o.shift, e.status, e.is_reinstatement
        FROM enrollment e
        JOIN student s ON s.id = e.student_id
        JOIN academic_period p ON p.id = e.period_id
        JOIN career_offering o ON o.id = e.offering_id
        JOIN career c ON c.id = o.career_id
        JOIN campus k ON k.id = o.campus_id
    """,
    "student_modules": """
        SELECT s.student_code, p.code AS period_code, m.code AS module_code,
               sm.final_grade, sm.status, sm.attempt_number
        FROM student_module sm
        JOIN enrollment e ON e.id = sm.enrollment_id
        JOIN student s ON s.id = e.student_id
        JOIN academic_period p ON p.id = e.period_id
        JOIN module m ON m.id = sm.module_id
    """,
}


@dataclass
class OltpData:
    campuses: pd.DataFrame
    careers: pd.DataFrame
    offerings: pd.DataFrame
    periods: pd.DataFrame
    modules: pd.DataFrame
    students: pd.DataFrame
    enrollments: pd.DataFrame
    student_modules: pd.DataFrame


def extract_oltp(engine):
    with engine.connect() as conn:
        frames = {name: pd.read_sql_query(sql, conn) for name, sql in _QUERIES.items()}
    frames["student_modules"]["final_grade"] = frames["student_modules"]["final_grade"].astype("float64")
    return OltpData(**frames)


def extract_historical(path):
    # Read everything as raw text: cleansing and typing belong to the transform stage.
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
