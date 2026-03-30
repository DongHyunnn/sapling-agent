from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
from typing import TypedDict


class SessionRecord(TypedDict):
    id: str
    created: bool


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def create_session(conn: sqlite3.Connection, workspace_id: str, reuse_active: bool = False) -> SessionRecord:
    if reuse_active:
        row = conn.execute(
            "SELECT id FROM sessions WHERE workspace_id = ? AND status = 'active' ORDER BY last_heartbeat_at DESC, id ASC LIMIT 1",
            (workspace_id,),
        ).fetchone()
        if row:
            return {"id": row["id"], "created": False}

    session_id = f"sess_{uuid.uuid4().hex[:12]}"
    now = _utc_now()
    conn.execute(
        "INSERT INTO sessions(id, workspace_id, status, started_at, last_heartbeat_at) VALUES (?, ?, 'active', ?, ?)",
        (session_id, workspace_id, now, now),
    )
    conn.commit()
    return {"id": session_id, "created": True}
