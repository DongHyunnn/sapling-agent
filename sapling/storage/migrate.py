from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path


def migrations_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "migrations"


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def apply_migrations(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)"
    )

    for path in sorted(migrations_dir().glob("*.sql")):
        version = path.stem
        row = conn.execute(
            "SELECT version FROM schema_migrations WHERE version = ?", (version,)
        ).fetchone()
        if row:
            continue

        conn.executescript(path.read_text(encoding="utf-8"))
        conn.execute(
            "INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
            (version, utc_now()),
        )
        conn.commit()
