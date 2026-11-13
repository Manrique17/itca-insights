import os
import random
import sys
import time

import psycopg

from simulation import simulate
from writers import write_historical_csv, write_oltp

DEFAULT_SEED = 2026
DEFAULT_NUM_STUDENTS = 1500


def _connect(url, attempts=10):
    for attempt in range(1, attempts + 1):
        try:
            return psycopg.connect(url)
        except psycopg.OperationalError:
            if attempt == attempts:
                raise
            time.sleep(2)


def main():
    url = os.environ["DATABASE_URL"]
    csv_path = os.environ.get("CSV_PATH", "historical_periods.csv")
    seed = int(os.environ.get("SEED", DEFAULT_SEED))
    num_students = int(os.environ.get("NUM_STUDENTS", DEFAULT_NUM_STUDENTS))

    dataset = simulate(seed=seed, num_students=num_students)
    csv_rows = write_historical_csv(csv_path, dataset, random.Random(seed + 1))
    print(f"historical CSV: {csv_rows} rows -> {csv_path}")

    with _connect(url) as conn:
        if conn.execute("SELECT count(*) FROM student").fetchone()[0] > 0:
            print("OLTP already seeded, skipping")
            return 0
        counts = write_oltp(conn, dataset)
    print(f"OLTP seeded: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
