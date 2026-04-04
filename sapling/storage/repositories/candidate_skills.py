from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from typing import TypedDict


class CandidateSkillRecord(TypedDict):
    id: str
    workspace_id: str
    title: str
    status: str
    confidence: float
    occurrence_count: int
    revision: int
    created_at: str
    summary: str | None
    evidence_ids: list[str]
    source_session_ids: list[str]
    promotion_note: str | None
    dismissal_reason: str | None


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _dump_list(values: list[str]) -> str:
    return json.dumps(values, ensure_ascii=False)


def _load_list(raw: str) -> list[str]:
    return json.loads(raw)


def _row_to_record(row: sqlite3.Row) -> CandidateSkillRecord:
    return {
        "id": row["id"],
        "workspace_id": row["workspace_id"],
        "title": row["title"],
        "status": row["status"],
        "confidence": row["confidence"],
        "occurrence_count": row["occurrence_count"],
        "revision": row["revision"],
        "created_at": row["created_at"],
        "summary": row["summary"],
        "evidence_ids": _load_list(row["evidence_ids"]),
        "source_session_ids": _load_list(row["source_session_ids"]),
        "promotion_note": row["promotion_note"],
        "dismissal_reason": row["dismissal_reason"],
    }


def _append_event(conn: sqlite3.Connection, workspace_id: str, event_type: str, payload: dict[str, object]) -> None:
    conn.execute(
        "INSERT INTO events(workspace_id, session_id, event_type, payload_json, created_at) VALUES (?, NULL, ?, ?, ?)",
        (workspace_id, event_type, json.dumps(payload, ensure_ascii=False), _utc_now()),
    )


def create_candidate_skill(
    conn: sqlite3.Connection,
    workspace_id: str,
    title: str,
    status: str,
    confidence: float,
    occurrence_count: int,
    *,
    revision: int = 1,
    created_at: str | None = None,
    summary: str | None = None,
    evidence_ids: list[str] | None = None,
    source_session_ids: list[str] | None = None,
    promotion_note: str | None = None,
    dismissal_reason: str | None = None,
) -> CandidateSkillRecord:
    candidate_id = f"cand_{uuid.uuid4().hex[:12]}"
    conn.execute(
        """
        INSERT INTO candidate_skills(
          id, workspace_id, title, status, confidence, occurrence_count, revision, created_at,
          summary, evidence_ids, source_session_ids, promotion_note, dismissal_reason
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            candidate_id,
            workspace_id,
            title,
            status,
            confidence,
            occurrence_count,
            revision,
            created_at or _utc_now(),
            summary,
            _dump_list(evidence_ids or []),
            _dump_list(source_session_ids or []),
            promotion_note,
            dismissal_reason,
        ),
    )
    _append_event(
        conn,
        workspace_id,
        "candidate_skill.created",
        {"candidate_id": candidate_id, "status": status, "title": title},
    )
    conn.commit()
    row = conn.execute("SELECT * FROM candidate_skills WHERE id = ?", (candidate_id,)).fetchone()
    assert row is not None
    return _row_to_record(row)


def list_candidate_skills(
    conn: sqlite3.Connection,
    workspace_id: str,
    statuses: list[str] | None = None,
) -> list[CandidateSkillRecord]:
    if statuses:
        placeholders = ", ".join("?" for _ in statuses)
        rows = conn.execute(
            f"SELECT * FROM candidate_skills WHERE workspace_id = ? AND status IN ({placeholders}) ORDER BY confidence DESC, id ASC",
            (workspace_id, *statuses),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM candidate_skills WHERE workspace_id = ? ORDER BY confidence DESC, id ASC",
            (workspace_id,),
        ).fetchall()
    return [_row_to_record(row) for row in rows]


def review_candidate_skill(
    conn: sqlite3.Connection,
    workspace_id: str,
    candidate_id: str,
    action: str,
    revision: int,
    *,
    note: str | None = None,
) -> CandidateSkillRecord:
    row = conn.execute("SELECT * FROM candidate_skills WHERE id = ? AND workspace_id = ?", (candidate_id, workspace_id)).fetchone()
    if row is None:
        raise ValueError("candidate_not_found")
    current = _row_to_record(row)
    if current["revision"] != revision:
        raise ValueError("candidate_revision_conflict")

    if action == "promote":
        new_status = "promoted"
        promotion_note = note
        dismissal_reason = current["dismissal_reason"]
    elif action == "dismiss":
        new_status = "dismissed"
        promotion_note = current["promotion_note"]
        dismissal_reason = note
    elif action == "defer":
        new_status = current["status"]
        promotion_note = current["promotion_note"]
        dismissal_reason = current["dismissal_reason"]
    else:
        raise ValueError("invalid_candidate_action")

    updated = conn.execute(
        "UPDATE candidate_skills SET status = ?, revision = ?, promotion_note = ?, dismissal_reason = ? WHERE id = ? AND revision = ?",
        (new_status, revision + 1, promotion_note, dismissal_reason, candidate_id, revision),
    )
    if updated.rowcount == 0:
        raise ValueError("candidate_revision_conflict")
    _append_event(
        conn,
        current["workspace_id"],
        "candidate_skill.reviewed",
        {
            "candidate_id": candidate_id,
            "action": action,
            "new_status": new_status,
            "revision": revision + 1,
        },
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM candidate_skills WHERE id = ?", (candidate_id,)).fetchone()
    assert updated is not None
    return _row_to_record(updated)
