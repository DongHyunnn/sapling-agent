from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
import json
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


def focus_session(conn: sqlite3.Connection, workspace_id: str, session_id: str, focused_at: str | None = None) -> None:
    timestamp = focused_at or _utc_now()
    updated = conn.execute(
        "UPDATE sessions SET last_focused_at = ?, last_heartbeat_at = ? WHERE id = ? AND workspace_id = ?",
        (timestamp, timestamp, session_id, workspace_id),
    )
    if updated.rowcount == 0:
        raise ValueError("session_not_found")
    conn.execute(
        "INSERT INTO events(workspace_id, session_id, event_type, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (
            workspace_id,
            session_id,
            "session.focus",
            json.dumps({"session_id": session_id, "focused_at": timestamp}, ensure_ascii=False),
            timestamp,
        ),
    )
    conn.commit()
