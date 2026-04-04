from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
from typing import TypedDict


class RuntimeRunRecord(TypedDict):
    id: str
    workspace_id: str
    session_id: str
    task_id: str
    decision_id: str
    selected_mode: str
    selected_runtime: str
    status: str
    created_at: str
    completed_at: str | None
    outcome_summary: str | None


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _row_to_record(row: sqlite3.Row) -> RuntimeRunRecord:
    return {
        "id": row["id"],
        "workspace_id": row["workspace_id"],
        "session_id": row["session_id"],
        "task_id": row["task_id"],
        "decision_id": row["decision_id"],
        "selected_mode": row["selected_mode"],
        "selected_runtime": row["selected_runtime"],
        "status": row["status"],
        "created_at": row["created_at"],
        "completed_at": row["completed_at"],
        "outcome_summary": row["outcome_summary"],
    }


def create_runtime_run(
    conn: sqlite3.Connection,
    workspace_id: str,
    session_id: str,
    task_id: str,
    decision_id: str,
    selected_mode: str,
    selected_runtime: str,
    *,
    status: str = "pending",
) -> RuntimeRunRecord:
    decision = conn.execute(
        "SELECT id, selected_mode, selected_runtime FROM routing_decisions WHERE id = ? AND workspace_id = ? AND session_id = ? AND task_id = ?",
        (decision_id, workspace_id, session_id, task_id),
    ).fetchone()
    if decision is None:
        raise ValueError("decision_not_found")
    if decision["selected_mode"] != selected_mode or decision["selected_runtime"] != selected_runtime:
        raise ValueError("decision_runtime_mismatch")

    run_id = f"run_{uuid.uuid4().hex[:12]}"
    created_at = _utc_now()
    conn.execute(
        """
        INSERT INTO runtime_runs(
          id, workspace_id, session_id, task_id, decision_id, selected_mode,
          selected_runtime, status, created_at, completed_at, outcome_summary
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL)
        """,
        (run_id, workspace_id, session_id, task_id, decision_id, selected_mode, selected_runtime, status, created_at),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM runtime_runs WHERE id = ?", (run_id,)).fetchone()
    assert row is not None
    return _row_to_record(row)


def get_runtime_run(conn: sqlite3.Connection, run_id: str) -> RuntimeRunRecord | None:
    row = conn.execute("SELECT * FROM runtime_runs WHERE id = ?", (run_id,)).fetchone()
    if row is None:
        return None
    return _row_to_record(row)


def resolve_decision_id_for_run(conn: sqlite3.Connection, run_id: str) -> str | None:
    row = conn.execute("SELECT decision_id FROM runtime_runs WHERE id = ?", (run_id,)).fetchone()
    if row is None:
        return None
    return row["decision_id"]


def complete_runtime_run(
    conn: sqlite3.Connection,
    run_id: str,
    status: str,
    *,
    outcome_summary: str | None = None,
    completed_at: str | None = None,
) -> RuntimeRunRecord:
    timestamp = completed_at or _utc_now()
    updated = conn.execute(
        "UPDATE runtime_runs SET status = ?, completed_at = ?, outcome_summary = ? WHERE id = ?",
        (status, timestamp, outcome_summary, run_id),
    )
    if updated.rowcount == 0:
        raise ValueError("run_not_found")
    conn.commit()
    row = conn.execute("SELECT * FROM runtime_runs WHERE id = ?", (run_id,)).fetchone()
    assert row is not None
    return _row_to_record(row)
