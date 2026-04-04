from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from typing import TypedDict


class RoutingDecisionRecord(TypedDict):
    id: str
    workspace_id: str
    session_id: str
    task_id: str
    selected_mode: str
    selected_runtime: str
    reason_code: str
    confidence: float
    created_at: str
    matched_rule_ids: list[str]
    considered_paths: list[str]
    requires_ack: bool
    outcome: str


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _dump_list(values: list[str]) -> str:
    return json.dumps(values, ensure_ascii=False)


def _load_list(raw: str) -> list[str]:
    return json.loads(raw)


def _row_to_record(row: sqlite3.Row) -> RoutingDecisionRecord:
    return {
        "id": row["id"],
        "workspace_id": row["workspace_id"],
        "session_id": row["session_id"],
        "task_id": row["task_id"],
        "selected_mode": row["selected_mode"],
        "selected_runtime": row["selected_runtime"],
        "reason_code": row["reason_code"],
        "confidence": row["confidence"],
        "created_at": row["created_at"],
        "matched_rule_ids": _load_list(row["matched_rule_ids"]),
        "considered_paths": _load_list(row["considered_paths"]),
        "requires_ack": bool(row["requires_ack"]),
        "outcome": row["outcome"],
    }


def create_routing_decision(
    conn: sqlite3.Connection,
    workspace_id: str,
    session_id: str,
    task_id: str,
    selected_mode: str,
    selected_runtime: str,
    reason_code: str,
    confidence: float,
    *,
    matched_rule_ids: list[str] | None = None,
    considered_paths: list[str] | None = None,
    requires_ack: bool = False,
    outcome: str = "pending",
) -> RoutingDecisionRecord:
    decision_id = f"route_{uuid.uuid4().hex[:12]}"
    created_at = _utc_now()
    conn.execute(
        """
        INSERT INTO routing_decisions(
          id, workspace_id, session_id, task_id, selected_mode, selected_runtime,
          reason_code, confidence, created_at, matched_rule_ids, considered_paths, requires_ack, outcome
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            decision_id,
            workspace_id,
            session_id,
            task_id,
            selected_mode,
            selected_runtime,
            reason_code,
            confidence,
            created_at,
            _dump_list(matched_rule_ids or []),
            _dump_list(considered_paths or []),
            int(requires_ack),
            outcome,
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM routing_decisions WHERE id = ?", (decision_id,)).fetchone()
    assert row is not None
    return _row_to_record(row)


def get_routing_decision(conn: sqlite3.Connection, decision_id: str) -> RoutingDecisionRecord | None:
    row = conn.execute("SELECT * FROM routing_decisions WHERE id = ?", (decision_id,)).fetchone()
    if row is None:
        return None
    return _row_to_record(row)
