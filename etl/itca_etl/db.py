import time

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError


def connect(url, attempts=10):
    engine = create_engine(url, future=True)
    for attempt in range(1, attempts + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return engine
        except OperationalError:
            if attempt == attempts:
                raise
            time.sleep(2)
