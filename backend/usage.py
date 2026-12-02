import os
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing
from fastapi import HTTPException

MAX_DAILY_ROWS = int(os.getenv("MAX_DAILY_ROWS", "500"))

DB_PATH = Path(
    os.getenv(
        "USAGE_DB_PATH",
        str(
            Path(__file__).resolve().parent.parent
            / "data"
            / "usage.db"
        ),
    )
)


def current_date():
    return datetime.now(timezone.utc).date().isoformat()


def connect():
    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
        mode=0o700,
    )

    connection = sqlite3.connect(
        DB_PATH,
        timeout=10,
    )

    connection.execute("PRAGMA busy_timeout=10000")

    return connection


def initialize():
    with closing(connect()) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS daily_usage (
                date TEXT PRIMARY KEY,
                rows INTEGER NOT NULL DEFAULT 0
                    CHECK(rows >= 0)
            )
        """)
        db.commit()


def reserve_rows(count: int):
    if count < 0:
        raise ValueError("Invalid row count")

    initialize()
    today = current_date()

    with closing(connect()) as db:
        try:
            db.execute("BEGIN IMMEDIATE")

            db.execute("""
                INSERT OR IGNORE INTO daily_usage
                (date, rows)
                VALUES (?, 0)
            """, (today,))

            result = db.execute("""
                SELECT rows FROM daily_usage
                WHERE date = ?
            """, (today,)).fetchone()

            used = result[0]

            if used + count > MAX_DAILY_ROWS:
                raise HTTPException(
                    status_code=429,
                    detail="Daily classification quota exceeded",
                )

            db.execute("""
                UPDATE daily_usage
                SET rows = rows + ?
                WHERE date = ?
            """, (count, today))

            db.commit()

        except Exception:
            db.rollback()
            raise


def get_usage():
    initialize()
    today = current_date()

    with closing(connect()) as db:
        result = db.execute("""
            SELECT rows FROM daily_usage
            WHERE date = ?
        """, (today,)).fetchone()

    used = result[0] if result else 0

    return {
        "date": today,
        "used": used,
        "limit": MAX_DAILY_ROWS,
        "remaining": max(0, MAX_DAILY_ROWS - used),
    }
