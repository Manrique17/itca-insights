import sys

from itca_etl.config import load_settings
from itca_etl.db import connect
from itca_etl.extract import extract_historical, extract_oltp


def run(settings):
    oltp = extract_oltp(connect(settings.oltp_url))
    historical = extract_historical(settings.csv_path)
    print(f"extracted OLTP: students={len(oltp.students)} enrollments={len(oltp.enrollments)} "
          f"student_modules={len(oltp.student_modules)}")
    print(f"extracted historical CSV: rows={len(historical)}")
    return 0


def main():
    return run(load_settings())


if __name__ == "__main__":
    sys.exit(main())
