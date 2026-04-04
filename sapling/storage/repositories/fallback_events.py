from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from typing import TypedDict


class FallbackEventRecord(TypedDict):
    id: str
    workspace_id: str
    session_id: str
    event_type: str
    status: str
    reason_code: str
    created_at: str
    proposed_action: str | None
    next_action: str | None
    decision_id: str | None
    acknowledged_at: str | None


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _row_to_record(row: sqlite3.Row) -> FallbackEventRecord:
    return {
        "id": row["id"],
        "workspace_id": row["workspace_id"],
        "session_id": row["session_id"],
        "event_type": row["event_type"],
        "status": row["status"],
        "reason_code": row["reason_code"],
        "created_at": row["created_at"],
        "proposed_action": row["proposed_action"],
        "next_action": row["next_action"],
        "decision_id": row["decision_id"],
        "acknowledged_at": row["acknowledged_at"],
    }


def _append_event(
    conn: sqlite3.Connection,
    workspace_id: str,
    session_id: str,
    event_type: str,
    payload: dict[str, object],
    created_at: str,
) -> None:
    conn.execute(
        "INSERT INTO events(workspace_id, session_id, event_type, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (workspace_id, session_id, event_type, json.dumps(payload, ensure_ascii=False), created_at),
    )


def create_fallback_event(
    conn: sqlite3.Connection,
    workspace_id: str,
    session_id: str,
    reason_code: str,
    *,
    proposed_action: str | None = None,
    decision_id: str | None = None,
) -> FallbackEventRecord:
    event_id = f"fb_{uuid.uuid4().hex[:12]}"
    created_at = _utc_now()
    conn.execute(
        """
        INSERT INTO fallback_events(
          id, workspace_id, session_id, event_type, status, reason_code, created_at,
          proposed_action, next_action, decision_id, acknowledged_at
        ) VALUES (?, ?, ?, 'fallback_required', 'pending', ?, ?, ?, NULL, ?, NULL)
        """,
        (event_id, workspace_id, session_id, reason_code, created_at, proposed_action, decision_id),
    )
    _append_event(
        conn,
        workspace_id,
        session_id,
        "fallback_required",
        {"event_id": event_id, "reason_code": reason_code, "proposed_action": proposed_action, "decision_id": decision_id},
        created_at,
    )
    conn.commit()
    row = conn.execute("SELECT * FROM fallback_events WHERE id = ?", (event_id,)).fetchone()
    assert row is not None
    return _row_to_record(row)


def list_fallback_events(
    conn: sqlite3.Connection,
    workspace_id: str,
    statuses: list[str] | None = None,
) -> list[FallbackEventRecord]:
    if statuses:
        placeholders = ", ".join("?" for _ in statuses)
        rows = conn.execute(
            f"SELECT * FROM fallback_events WHERE workspace_id = ? AND status IN ({placeholders}) ORDER BY created_at DESC, id ASC",
            (workspace_id, *statuses),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM fallback_events WHERE workspace_id = ? ORDER BY created_at DESC, id ASC",
            (workspace_id,),
        ).fetchall()
    return [_row_to_record(row) for row in rows]


def respond_fallback_event(
    conn: sqlite3.Connection,
    workspace_id: str,
    event_id: str,
    user_action: str,
) -> FallbackEventRecord:
    row = conn.execute("SELECT * FROM fallback_events WHERE id = ? AND workspace_id = ?", (event_id, workspace_id)).fetchone()
    if row is None:
        raise ValueError("fallback_not_found")
    current = _row_to_record(row)
    if current["status"] != "pending":
        raise ValueError("fallback_already_resolved")
    if user_action not in {"approve", "reject"}:
        raise ValueError("invalid_user_action")

    event_type = "fallback_approved" if user_action == "approve" else "fallback_rejected"
    status = "approved" if user_action == "approve" else "rejected"
    next_action = "delegate_to_host" if user_action == "approve" else None
    acknowledged_at = _utc_now()
    conn.execute(
        "UPDATE fallback_events SET event_type = ?, status = ?, next_action = ?, acknowledged_at = ? WHERE id = ?",
        (event_type, status, next_action, acknowledged_at, event_id),
    )
    _append_event(
        conn,
        current["workspace_id"],
        current["session_id"],
        event_type,
        {"event_id": event_id, "status": status, "next_action": next_action},
        acknowledged_at,
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM fallback_events WHERE id = ?", (event_id,)).fetchone()
    assert updated is not None
    return _row_to_record(updated)
