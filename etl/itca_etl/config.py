import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    oltp_url: str
    dw_url: str
    csv_path: str
    pseudonym_salt: str


def load_settings():
    return Settings(
        oltp_url=os.environ["OLTP_URL"],
        dw_url=os.environ["DW_URL"],
        csv_path=os.environ.get("CSV_PATH", "/data/historical_periods.csv"),
        pseudonym_salt=os.environ.get("PSEUDONYM_SALT", "itca-insights"),
    )
