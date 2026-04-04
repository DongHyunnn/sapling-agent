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


def list_workspace_conventions(conn: sqlite3.Connection, workspace_id: str) -> list[WorkspaceConventionRecord]:
    rows = conn.execute(
        "SELECT * FROM workspace_conventions WHERE workspace_id = ? ORDER BY confidence DESC, key ASC",
        (workspace_id,),
    ).fetchall()
    return [_row_to_record(row) for row in rows]
