import sys

from itca_etl.config import load_settings
from itca_etl.db import connect
from itca_etl.extract import extract_historical, extract_oltp
from itca_etl.indicators import cohort_dropout_rate, enrollment_variation, module_failure_rate
from itca_etl.transform import clean_historical, flag_dropouts, unify


def run(settings):
    oltp = extract_oltp(connect(settings.oltp_url))
    historical = extract_historical(settings.csv_path)
    print(f"extracted OLTP: students={len(oltp.students)} enrollments={len(oltp.enrollments)} "
          f"student_modules={len(oltp.student_modules)}")
    print(f"extracted historical CSV: rows={len(historical)}")

    clean, rejected = clean_historical(historical)
    unified = flag_dropouts(unify(oltp, clean))
    print(f"cleaned CSV: kept={len(clean)} removed_duplicates={len(historical) - len(clean)} "
          f"quarantined_grades={rejected['reason'].value_counts().to_dict()}")
    print(f"unified: students={len(unified.students)} enrollments={len(unified.enrollments)} "
          f"module_records={len(unified.module_records)} "
          f"outcomes={unified.students['outcome'].value_counts().to_dict()}")

    cohorts = cohort_dropout_rate(unified.students)
    failures = module_failure_rate(unified.module_records)
    variation = enrollment_variation(unified.enrollments)
    print(f"indicators: cohort_rows={len(cohorts)} module_rows={len(failures)} variation_rows={len(variation)}")
    return 0


def main():
    return run(load_settings())


if __name__ == "__main__":
    sys.exit(main())
