from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from typing import TypedDict


class CheckpointRecord(TypedDict):
    id: str
    snapshot_id: str


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def create_checkpoint(
    conn: sqlite3.Connection,
    workspace_id: str,
    session_id: str,
    reason: str,
    note: str | None = None,
) -> CheckpointRecord:
    row = conn.execute(
        """
        SELECT id FROM resume_snapshots
        WHERE workspace_id = ? AND session_id = ?
        ORDER BY snapshot_timestamp DESC, id DESC
        LIMIT 1
        """,
        (workspace_id, session_id),
    ).fetchone()
    if row is None:
        raise ValueError("session_not_active")

    checkpoint_id = f"chk_{uuid.uuid4().hex[:12]}"
    now = _utc_now()
    conn.execute(
        "INSERT INTO checkpoints(id, workspace_id, session_id, created_at, reason, snapshot_id, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (checkpoint_id, workspace_id, session_id, now, reason, row["id"], note),
    )
    conn.execute(
        "INSERT INTO events(workspace_id, session_id, event_type, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (
            workspace_id,
            session_id,
            "checkpoint.create",
            json.dumps({"checkpoint_id": checkpoint_id, "snapshot_id": row["id"], "reason": reason, "note": note}, ensure_ascii=False),
            now,
        ),
    )
    conn.commit()
    return {"id": checkpoint_id, "snapshot_id": row["id"]}
