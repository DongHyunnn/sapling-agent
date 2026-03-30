from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from typing import TypedDict


class SnapshotWriteResult(TypedDict):
    id: str
    timestamp: str


class SnapshotRecord(TypedDict):
    snapshot_id: str
    workspace_id: str
    selected_session_id: str
    resume_reason: str
    task_summary: str
    recommended_next_steps: list[str]
    open_questions: list[str]
    last_active_files: list[str]
    last_active_artifacts: list[str]
    blockers: list[str]
    snapshot_timestamp: str


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _dump(value: list[str]) -> str:
    return json.dumps(value, ensure_ascii=False)


def _load(value: str) -> list[str]:
    return json.loads(value)


def _select_workspace_head(conn: sqlite3.Connection, workspace_id: str) -> sqlite3.Row | None:
    row = conn.execute(
        """
        WITH latest_snapshots AS (
          SELECT rs.*
          FROM resume_snapshots rs
          JOIN (
            SELECT session_id, MAX(snapshot_timestamp) AS max_snapshot_timestamp
            FROM resume_snapshots
            WHERE workspace_id = ?
            GROUP BY session_id
          ) latest
            ON rs.session_id = latest.session_id
           AND rs.snapshot_timestamp = latest.max_snapshot_timestamp
          WHERE rs.workspace_id = ?
        ),
        latest_checkpoints AS (
          SELECT c.session_id, MAX(c.created_at) AS last_checkpoint_at
          FROM checkpoints c
          WHERE c.workspace_id = ?
          GROUP BY c.session_id
        )
        SELECT
          ls.id,
          ls.workspace_id,
          ls.session_id,
          ls.snapshot_timestamp,
          ls.resume_reason,
          ls.task_summary,
          ls.recommended_next_steps,
          ls.open_questions,
          ls.last_active_files,
          ls.last_active_artifacts,
          ls.blockers,
          CASE WHEN w.primary_session_id = ls.session_id THEN 1 ELSE 0 END AS is_primary,
          s.last_focused_at,
          lc.last_checkpoint_at,
          s.last_heartbeat_at
        FROM latest_snapshots ls
        JOIN sessions s ON s.id = ls.session_id AND s.workspace_id = ls.workspace_id
        JOIN workspaces w ON w.id = ls.workspace_id
        LEFT JOIN latest_checkpoints lc ON lc.session_id = ls.session_id
        WHERE ls.workspace_id = ? AND s.status = 'active'
        ORDER BY
          is_primary DESC,
          CASE WHEN s.last_focused_at IS NULL THEN 0 ELSE 1 END DESC,
          s.last_focused_at DESC,
          CASE WHEN lc.last_checkpoint_at IS NULL THEN 0 ELSE 1 END DESC,
          lc.last_checkpoint_at DESC,
          s.last_heartbeat_at DESC,
          ls.session_id ASC
        LIMIT 1
        """,
        (workspace_id, workspace_id, workspace_id, workspace_id),
    ).fetchone()
    return row


def select_preferred_session_id(conn: sqlite3.Connection, workspace_id: str) -> str | None:
    row = _select_workspace_head(conn, workspace_id)
    if row is not None:
        return row["session_id"]
    active = conn.execute(
        "SELECT id FROM sessions WHERE workspace_id = ? AND status = 'active' ORDER BY last_heartbeat_at DESC, id ASC LIMIT 1",
        (workspace_id,),
    ).fetchone()
    if active is None:
        return None
    return active["id"]


def write_resume_snapshot(
    conn: sqlite3.Connection,
    workspace_id: str,
    session_id: str,
    resume_reason: str,
    task_summary: str,
    recommended_next_steps: list[str],
    open_questions: list[str] | None = None,
    last_active_files: list[str] | None = None,
    last_active_artifacts: list[str] | None = None,
    blockers: list[str] | None = None,
) -> SnapshotWriteResult:
    snapshot_id = f"snap_{uuid.uuid4().hex[:12]}"
    now = _utc_now()
    conn.execute(
        """
        INSERT INTO resume_snapshots(
          id, workspace_id, session_id, snapshot_timestamp, resume_reason, task_summary,
          recommended_next_steps, open_questions, last_active_files, last_active_artifacts, blockers
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            snapshot_id,
            workspace_id,
            session_id,
            now,
            resume_reason,
            task_summary,
            _dump(recommended_next_steps),
            _dump(open_questions or []),
            _dump(last_active_files or []),
            _dump(last_active_artifacts or []),
            _dump(blockers or []),
        ),
    )
    conn.execute(
        """
        INSERT INTO workspace_resume_head(workspace_id, session_id, snapshot_id, computed_at, selection_reason)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(workspace_id) DO UPDATE SET
          session_id=excluded.session_id,
          snapshot_id=excluded.snapshot_id,
          computed_at=excluded.computed_at,
          selection_reason=excluded.selection_reason
        """,
        (workspace_id, session_id, snapshot_id, now, "latest_session_snapshot"),
    )
    conn.execute(
        "UPDATE sessions SET last_heartbeat_at = ? WHERE id = ? AND workspace_id = ?",
        (now, session_id, workspace_id),
    )
    conn.commit()
    return {"id": snapshot_id, "timestamp": now}


def get_resume_snapshot(conn: sqlite3.Connection, workspace_id: str, session_id: str | None = None) -> SnapshotRecord | None:
    if session_id is not None:
        row = conn.execute(
            """
            SELECT * FROM resume_snapshots
            WHERE workspace_id = ? AND session_id = ?
            ORDER BY snapshot_timestamp DESC, id DESC
            LIMIT 1
            """,
            (workspace_id, session_id),
        ).fetchone()
        if row is None:
            return None
        selected_session_id = session_id
    else:
        row = _select_workspace_head(conn, workspace_id)
        if row is None:
            return None
        selected_session_id = row["session_id"]
        conn.execute(
            """
            INSERT INTO workspace_resume_head(workspace_id, session_id, snapshot_id, computed_at, selection_reason)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(workspace_id) DO UPDATE SET
              session_id=excluded.session_id,
              snapshot_id=excluded.snapshot_id,
              computed_at=excluded.computed_at,
              selection_reason=excluded.selection_reason
            """,
            (workspace_id, selected_session_id, row["id"], _utc_now(), "derived_resume_reducer"),
        )
        conn.commit()

    return {
        "snapshot_id": row["id"],
        "workspace_id": row["workspace_id"],
        "selected_session_id": selected_session_id,
        "resume_reason": row["resume_reason"],
        "task_summary": row["task_summary"],
        "recommended_next_steps": _load(row["recommended_next_steps"]),
        "open_questions": _load(row["open_questions"]),
        "last_active_files": _load(row["last_active_files"]),
        "last_active_artifacts": _load(row["last_active_artifacts"]),
        "blockers": _load(row["blockers"]),
        "snapshot_timestamp": row["snapshot_timestamp"],
    }
