from __future__ import annotations

from typing import Any


def search_rings(conn: Any, workspace_id: str, *, limit: int = 10) -> dict[str, list[dict[str, object]]]:
    snapshots = conn.execute(
        "SELECT id, session_id, snapshot_timestamp, task_summary FROM resume_snapshots WHERE workspace_id = ? ORDER BY snapshot_timestamp DESC, id DESC LIMIT ?",
        (workspace_id, limit),
    ).fetchall()
    events = conn.execute(
        "SELECT event_type, created_at, payload_json FROM events WHERE workspace_id = ? ORDER BY created_at DESC, id DESC LIMIT ?",
        (workspace_id, limit),
    ).fetchall()
    checkpoints = conn.execute(
        "SELECT id, session_id, created_at, reason FROM checkpoints WHERE workspace_id = ? ORDER BY created_at DESC, id DESC LIMIT ?",
        (workspace_id, limit),
    ).fetchall()
    return {
        "resume_snapshots": [dict(row) for row in snapshots],
        "events": [dict(row) for row in events],
        "checkpoints": [dict(row) for row in checkpoints],
    }
