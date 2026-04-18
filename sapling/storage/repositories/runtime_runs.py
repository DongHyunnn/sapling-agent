from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
import json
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
    changed_files: list[str]


_ALLOWED_RUNTIME_RUN_STATUSES = frozenset({"pending", "running", "succeeded", "failed", "cancelled", "blocked_on_user"})
_COMPLETED_RUNTIME_RUN_STATUSES = frozenset({"succeeded", "failed", "cancelled", "blocked_on_user"})


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _validate_runtime_run_status(status: str, *, allow_in_progress: bool) -> None:
    allowed_statuses = _ALLOWED_RUNTIME_RUN_STATUSES if allow_in_progress else _COMPLETED_RUNTIME_RUN_STATUSES
    if status not in allowed_statuses:
        raise ValueError("invalid_runtime_run_status")


def _dump(value: list[str]) -> str:
    return json.dumps(value, ensure_ascii=False)


def _load(value: str | None) -> list[str]:
    if value is None:
        return []
    return [str(item) for item in json.loads(value)]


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
        "changed_files": _load(row["changed_files"]),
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
    _validate_runtime_run_status(status, allow_in_progress=True)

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
          selected_runtime, status, created_at, completed_at, outcome_summary, changed_files
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, '[]')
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


def resolve_run_id_for_decision(conn: sqlite3.Connection, decision_id: str) -> str | None:
    row = conn.execute(
        "SELECT id FROM runtime_runs WHERE decision_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
        (decision_id,),
    ).fetchone()
    if row is None:
        return None
    return row["id"]


def complete_runtime_run(
    conn: sqlite3.Connection,
    run_id: str,
    status: str,
    *,
    outcome_summary: str | None = None,
    changed_files: list[str] | None = None,
    completed_at: str | None = None,
) -> RuntimeRunRecord:
    _validate_runtime_run_status(status, allow_in_progress=False)

    timestamp = completed_at or _utc_now()
    updated = conn.execute(
        "UPDATE runtime_runs SET status = ?, completed_at = ?, outcome_summary = ?, changed_files = ? WHERE id = ?",
        (status, timestamp, outcome_summary, _dump(changed_files or []), run_id),
    )
    if updated.rowcount == 0:
        raise ValueError("run_not_found")
    conn.commit()
    row = conn.execute("SELECT * FROM runtime_runs WHERE id = ?", (run_id,)).fetchone()
    assert row is not None
    return _row_to_record(row)
