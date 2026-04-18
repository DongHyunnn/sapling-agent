from __future__ import annotations

import json
import sqlite3
from typing import TypedDict


class WorkspaceConventionRecord(TypedDict):
    workspace_id: str
    key: str
    statement: str
    status: str
    confidence: float
    evidence_count: int
    last_seen_at: str
    contradiction_count: int
    source_session_ids: list[str]
    confirmed_by_user: bool
    tags: list[str]


def _dump_list(values: list[str]) -> str:
    return json.dumps(values, ensure_ascii=False)


def _load_list(raw: str) -> list[str]:
    return json.loads(raw)


def _merge_unique(existing: list[str], incoming: list[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for value in [*existing, *incoming]:
        if value in seen:
            continue
        seen.add(value)
        merged.append(value)
    return merged


def _row_to_record(row: sqlite3.Row) -> WorkspaceConventionRecord:
    return {
        "workspace_id": row["workspace_id"],
        "key": row["key"],
        "statement": row["statement"],
        "status": row["status"],
        "confidence": row["confidence"],
        "evidence_count": row["evidence_count"],
        "last_seen_at": row["last_seen_at"],
        "contradiction_count": row["contradiction_count"],
        "source_session_ids": _load_list(row["source_session_ids"]),
        "confirmed_by_user": bool(row["confirmed_by_user"]),
        "tags": _load_list(row["tags"]),
    }


def _normalize_key(key: str) -> str:
    return "-".join(key.strip().lower().split())


def upsert_workspace_convention(
    conn: sqlite3.Connection,
    workspace_id: str,
    key: str,
    statement: str,
    status: str,
    confidence: float,
    evidence_count: int,
    last_seen_at: str,
    *,
    contradiction_count: int = 0,
    source_session_ids: list[str] | None = None,
    confirmed_by_user: bool = False,
    tags: list[str] | None = None,
) -> WorkspaceConventionRecord:
    normalized_key = _normalize_key(key)
    existing = conn.execute(
        "SELECT * FROM workspace_conventions WHERE workspace_id = ? AND key = ?",
        (workspace_id, normalized_key),
    ).fetchone()
    if existing is None:
        conn.execute(
            """
            INSERT INTO workspace_conventions(
              workspace_id, key, statement, status, confidence, evidence_count, last_seen_at,
              contradiction_count, source_session_ids, confirmed_by_user, tags
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                workspace_id,
                normalized_key,
                statement,
                status,
                confidence,
                evidence_count,
                last_seen_at,
                contradiction_count,
                _dump_list(source_session_ids or []),
                int(confirmed_by_user),
                _dump_list(tags or []),
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM workspace_conventions WHERE workspace_id = ? AND key = ?",
            (workspace_id, normalized_key),
        ).fetchone()
        assert row is not None
        return _row_to_record(row)

    current = _row_to_record(existing)
    merged_source_session_ids = _merge_unique(current["source_session_ids"], source_session_ids or [])
    merged_tags = _merge_unique(current["tags"], tags or [])
    next_status = status
    next_confidence = max(float(confidence), float(current["confidence"]))
    next_evidence_count = max(int(evidence_count), int(current["evidence_count"]))
    next_last_seen_at = last_seen_at if next_evidence_count > current["evidence_count"] else current["last_seen_at"]
    next_contradiction_count = max(int(contradiction_count), int(current["contradiction_count"]))
    next_confirmed_by_user = bool(current["confirmed_by_user"] or confirmed_by_user)

    if current["status"] == "retired":
        next_status = "retired"
    elif current["status"] == "stale":
        if next_evidence_count > current["evidence_count"]:
            next_status = "durable"
            next_confidence = max(next_confidence, 0.80)
        else:
            next_status = "stale"
            next_confidence = current["confidence"]
    elif current["confirmed_by_user"] and current["status"] == "durable":
        next_status = "durable"

    if (
        current["statement"] == statement
        and current["status"] == next_status
        and current["confidence"] == next_confidence
        and current["evidence_count"] == next_evidence_count
        and current["last_seen_at"] == next_last_seen_at
        and current["contradiction_count"] == next_contradiction_count
        and current["source_session_ids"] == merged_source_session_ids
        and current["confirmed_by_user"] == next_confirmed_by_user
        and current["tags"] == merged_tags
    ):
        return current

    conn.execute(
        """
        INSERT INTO workspace_conventions(
          workspace_id, key, statement, status, confidence, evidence_count, last_seen_at,
          contradiction_count, source_session_ids, confirmed_by_user, tags
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(workspace_id, key) DO UPDATE SET
          statement=excluded.statement,
          status=excluded.status,
          confidence=excluded.confidence,
          evidence_count=excluded.evidence_count,
          last_seen_at=excluded.last_seen_at,
          contradiction_count=excluded.contradiction_count,
          source_session_ids=excluded.source_session_ids,
          confirmed_by_user=excluded.confirmed_by_user,
          tags=excluded.tags
        """,
        (
            workspace_id,
            normalized_key,
            statement,
            next_status,
            next_confidence,
            next_evidence_count,
            next_last_seen_at,
            next_contradiction_count,
            _dump_list(merged_source_session_ids),
            int(next_confirmed_by_user),
            _dump_list(merged_tags),
        ),
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM workspace_conventions WHERE workspace_id = ? AND key = ?",
        (workspace_id, normalized_key),
    ).fetchone()
    assert row is not None
    return _row_to_record(row)


def list_workspace_conventions(conn: sqlite3.Connection, workspace_id: str) -> list[WorkspaceConventionRecord]:
    rows = conn.execute(
        "SELECT * FROM workspace_conventions WHERE workspace_id = ? ORDER BY confidence DESC, key ASC",
        (workspace_id,),
    ).fetchall()
    return [_row_to_record(row) for row in rows]
