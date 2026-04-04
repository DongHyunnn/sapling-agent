from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
from typing import TypedDict


class TaskRecord(TypedDict):
    id: str
    title: str


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def create_task(conn: sqlite3.Connection, workspace_id: str, session_id: str, title: str) -> TaskRecord:
    task_id = f"task_{uuid.uuid4().hex[:12]}"
    conn.execute(
        "INSERT INTO tasks(id, workspace_id, session_id, title, status, created_at) VALUES (?, ?, ?, ?, 'active', ?)",
        (task_id, workspace_id, session_id, title, _utc_now()),
    )
    conn.commit()
    return {"id": task_id, "title": title}


def get_latest_task(conn: sqlite3.Connection, workspace_id: str, session_id: str) -> TaskRecord | None:
    row = conn.execute(
        "SELECT id, title FROM tasks WHERE workspace_id = ? AND session_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
        (workspace_id, session_id),
    ).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "title": row["title"]}
