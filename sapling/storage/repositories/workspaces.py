from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict


class WorkspaceRecord(TypedDict):
    id: str
    path_alias: str
    created: bool


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _workspace_id(path: Path) -> str:
    digest = hashlib.sha256(str(path.resolve()).encode("utf-8")).hexdigest()[:12]
    return f"ws_{digest}"


def resolve_workspace(conn: sqlite3.Connection, workspace_path: Path) -> WorkspaceRecord:
    resolved = workspace_path.resolve()
    row = conn.execute(
        "SELECT id, path_alias, created_at FROM workspaces WHERE path_alias = ?",
        (str(resolved),),
    ).fetchone()
    if row:
        return {"id": row["id"], "path_alias": row["path_alias"], "created": False}

    workspace_id = _workspace_id(resolved)
    conn.execute(
        "INSERT INTO workspaces(id, path_alias, created_at) VALUES (?, ?, ?)",
        (workspace_id, str(resolved), _utc_now()),
    )
    conn.commit()
    return {"id": workspace_id, "path_alias": str(resolved), "created": True}


def pin_primary_session(
    conn: sqlite3.Connection,
    workspace_id: str,
    session_id: str | None,
    action: str,
    pinned_at: str | None = None,
) -> None:
    timestamp = pinned_at or _utc_now()
    if action == "set":
        if session_id is None:
            raise ValueError("pin_not_allowed")
        updated = conn.execute(
            "UPDATE workspaces SET primary_session_id = ?, primary_pinned_at = ? WHERE id = ?",
            (session_id, timestamp, workspace_id),
        )
        if updated.rowcount == 0:
            raise ValueError("workspace_not_found")
    elif action == "clear":
        updated = conn.execute(
            "UPDATE workspaces SET primary_session_id = NULL, primary_pinned_at = NULL WHERE id = ?",
            (workspace_id,),
        )
        if updated.rowcount == 0:
            raise ValueError("workspace_not_found")
    else:
        raise ValueError("pin_not_allowed")

    conn.execute(
        "INSERT INTO events(workspace_id, session_id, event_type, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (
            workspace_id,
            session_id,
            "workspace.pin_primary",
            json.dumps({"action": action, "session_id": session_id}, ensure_ascii=False),
            timestamp,
        ),
    )
    conn.commit()
