from __future__ import annotations

import sqlite3
from pathlib import Path


def default_db_path(workspace_path: Path) -> Path:
    return workspace_path / ".sapling" / "state.db"


def open_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
