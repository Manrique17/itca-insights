import json
import sys

from sqlalchemy import text

from itca_etl.config import load_settings
from itca_etl.db import connect
from itca_etl.extract import extract_historical, extract_oltp
from itca_etl.indicators import cohort_dropout_rate, enrollment_variation, module_failure_rate
from itca_etl.load import load_warehouse
from itca_etl.mining import bottleneck_modules, early_failure_correlation, risk_segments, student_features
from itca_etl.transform import clean_historical, flag_dropouts, unify


def _start_run(engine):
    with engine.begin() as conn:
        return conn.execute(text("INSERT INTO etl.run_log DEFAULT VALUES RETURNING run_id")).scalar_one()


def _finish_run(engine, run_id, status, rows=None, error=None):
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE etl.run_log SET finished_at = now(), status = :status, "
                 "rows_loaded = CAST(:rows AS jsonb), error_message = :error WHERE run_id = :run_id"),
            {"status": status, "rows": json.dumps(rows) if rows else None, "error": error, "run_id": run_id},
        )


def run(settings):
    dw = connect(settings.dw_url)
    run_id = _start_run(dw)
    try:
        oltp = extract_oltp(connect(settings.oltp_url))
        historical = extract_historical(settings.csv_path)
        print(f"extracted: oltp_students={len(oltp.students)} oltp_enrollments={len(oltp.enrollments)} "
              f"csv_rows={len(historical)}")

        clean, rejected = clean_historical(historical)
        unified = flag_dropouts(unify(oltp, clean))
        print(f"transformed: removed_duplicates={len(historical) - len(clean)} "
              f"quarantined_grades={rejected['reason'].value_counts().to_dict()} "
              f"outcomes={unified.students['outcome'].value_counts().to_dict()}")

        indicators = {
            "cohort_dropout": cohort_dropout_rate(unified.students),
            "module_failure": module_failure_rate(unified.module_records),
            "enrollment_variation": enrollment_variation(unified.enrollments),
        }
        features = student_features(unified)
        mining = {
            "risk": risk_segments(features),
            "correlation": early_failure_correlation(features),
            "bottleneck": bottleneck_modules(unified),
        }
        rows = load_warehouse(dw, oltp, unified, indicators, mining, settings.pseudonym_salt)
        rows["quarantined_grades"] = len(rejected)
    except Exception as exc:
        _finish_run(dw, run_id, "failed", error=str(exc))
        raise
    _finish_run(dw, run_id, "success", rows)
    print(f"loaded (run {run_id}): {rows}")
    return 0


def main():
    return run(load_settings())


if __name__ == "__main__":
    sys.exit(main())
