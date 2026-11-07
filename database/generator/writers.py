import csv

from catalog import CAMPUSES, CAREERS, MODULES, OFFERINGS, OLTP_FIRST_YEAR, PERIODS

CSV_COLUMNS = [
    "student_code", "first_name", "last_name", "gender", "birth_date", "department",
    "career_code", "campus_code", "modality", "shift", "admission_period",
    "period_code", "module_code", "final_grade", "module_status", "enrollment_status",
]
DUPLICATE_SHARE = 0.03
MESSY_TEXT_SHARE = 0.05
MISSING_GRADE_SHARE = 0.01
OUT_OF_RANGE_SHARE = 0.005


def _is_oltp(period_code):
    return int(period_code[:4]) >= OLTP_FIRST_YEAR


def _id_map(cur, table, key_sql):
    return {row[0]: row[1] for row in cur.execute(f"SELECT {key_sql}, id FROM {table}")}


def write_oltp(conn, dataset):
    oltp_enrollments = [e for e in dataset.enrollments if _is_oltp(e["period_code"])]
    oltp_codes = {e["student_code"] for e in oltp_enrollments}
    students = [s for s in dataset.students if s["student_code"] in oltp_codes]
    student_modules = [sm for sm in dataset.student_modules if _is_oltp(sm["period_code"])]

    with conn.cursor() as cur:
        cur.executemany("INSERT INTO campus (code, name, city) VALUES (%(code)s, %(name)s, %(city)s)", CAMPUSES)
        cur.executemany(
            "INSERT INTO career (code, name, level, duration_cycles) "
            "VALUES (%(code)s, %(name)s, %(level)s, %(duration_cycles)s)", CAREERS)
        cur.executemany(
            "INSERT INTO academic_period (code, year, cycle_number, sequence, start_date, end_date) "
            "VALUES (%(code)s, %(year)s, %(cycle_number)s, %(sequence)s, %(start_date)s, %(end_date)s)", PERIODS)
        careers = _id_map(cur, "career", "code")
        campuses = _id_map(cur, "campus", "code")
        periods = _id_map(cur, "academic_period", "code")

        cur.executemany(
            "INSERT INTO career_offering (career_id, campus_id, modality, shift) VALUES (%s, %s, %s, %s)",
            [(careers[o["career_code"]], campuses[o["campus_code"]], o["modality"], o["shift"]) for o in OFFERINGS])
        cur.executemany(
            "INSERT INTO module (code, name, credits, career_id, curriculum_cycle) VALUES (%s, %s, %s, %s, %s)",
            [(m["code"], m["name"], m["credits"], careers[m["career_code"]], m["curriculum_cycle"]) for m in MODULES])
        offerings = {
            (career, campus, modality, shift): offering_id
            for offering_id, career, campus, modality, shift in cur.execute(
                "SELECT o.id, c.code, k.code, o.modality, o.shift FROM career_offering o "
                "JOIN career c ON c.id = o.career_id JOIN campus k ON k.id = o.campus_id")
        }
        modules = _id_map(cur, "module", "code")

        cur.executemany(
            "INSERT INTO student (student_code, first_name, last_name, gender, birth_date, department, "
            "municipality, career_id, admission_period_id, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            [(s["student_code"], s["first_name"], s["last_name"], s["gender"], s["birth_date"], s["department"],
              s["municipality"], careers[s["career_code"]], periods[s["admission_period"]], s["status"])
             for s in students])
        student_ids = _id_map(cur, "student", "student_code")
        career_of = {s["student_code"]: s["career_code"] for s in students}

        cur.executemany(
            "INSERT INTO enrollment (student_id, period_id, offering_id, enrollment_date, status, "
            "is_reinstatement, withdrawal_date, withdrawal_reason) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            [(student_ids[e["student_code"]], periods[e["period_code"]],
              offerings[(career_of[e["student_code"]], e["campus_code"], e["modality"], e["shift"])],
              e["enrollment_date"], e["status"], e["is_reinstatement"], e["withdrawal_date"], e["withdrawal_reason"])
             for e in oltp_enrollments])
        enrollment_ids = {
            (student_code, period_code): enrollment_id
            for enrollment_id, student_code, period_code in cur.execute(
                "SELECT e.id, s.student_code, p.code FROM enrollment e "
                "JOIN student s ON s.id = e.student_id JOIN academic_period p ON p.id = e.period_id")
        }

        cur.executemany(
            "INSERT INTO student_module (enrollment_id, module_id, final_grade, status, attempt_number) "
            "VALUES (%s, %s, %s, %s, %s)",
            [(enrollment_ids[(sm["student_code"], sm["period_code"])], modules[sm["module_code"]],
              sm["final_grade"], sm["status"], sm["attempt_number"]) for sm in student_modules])

    return {"student": len(students), "enrollment": len(oltp_enrollments), "student_module": len(student_modules)}


def _messy(rng, value):
    variant = rng.randrange(3)
    if variant == 0:
        return value.lower()
    if variant == 1:
        return f"  {value} "
    return value.title()


def write_historical_csv(path, dataset, rng):
    students = {s["student_code"]: s for s in dataset.students}
    enrollments = {(e["student_code"], e["period_code"]): e for e in dataset.enrollments}

    rows = []
    for sm in dataset.student_modules:
        if _is_oltp(sm["period_code"]):
            continue
        student = students[sm["student_code"]]
        enrollment = enrollments[(sm["student_code"], sm["period_code"])]
        row = {
            "student_code": student["student_code"],
            "first_name": student["first_name"],
            "last_name": student["last_name"],
            "gender": student["gender"],
            "birth_date": student["birth_date"].isoformat(),
            "department": student["department"],
            "career_code": student["career_code"],
            "campus_code": student["campus_code"],
            "modality": student["modality"],
            "shift": student["shift"],
            "admission_period": student["admission_period"],
            "period_code": sm["period_code"],
            "module_code": sm["module_code"],
            "final_grade": "" if sm["final_grade"] is None else f"{sm['final_grade']:.1f}",
            "module_status": sm["status"],
            "enrollment_status": enrollment["status"],
        }

        if rng.random() < MESSY_TEXT_SHARE:
            for column in ("career_code", "campus_code", "department", "modality"):
                row[column] = _messy(rng, row[column])
        if row["final_grade"] and rng.random() < MISSING_GRADE_SHARE:
            row["final_grade"] = ""
        elif row["final_grade"] and rng.random() < OUT_OF_RANGE_SHARE:
            row["final_grade"] = rng.choice(["-1.0", "11.5", f"{float(row['final_grade']) * 10:.1f}"])

        rows.append(row)
        if rng.random() < DUPLICATE_SHARE:
            rows.append(dict(row))

    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)
