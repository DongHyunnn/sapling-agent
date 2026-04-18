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


def workspace_id_for_path(path: Path) -> str:
    digest = hashlib.sha256(str(path.resolve()).encode("utf-8")).hexdigest()[:12]
    return f"ws_{digest}"


def get_workspace(conn: sqlite3.Connection, workspace_path: Path) -> WorkspaceRecord | None:
    resolved = workspace_path.resolve()
    row = conn.execute(
        "SELECT id, path_alias, created_at FROM workspaces WHERE path_alias = ?",
        (str(resolved),),
    ).fetchone()
    if row:
        return {"id": row["id"], "path_alias": row["path_alias"], "created": False}

    return None


def get_workspace_by_id(conn: sqlite3.Connection, workspace_id: str) -> WorkspaceRecord | None:
    row = conn.execute(
        "SELECT id, path_alias, created_at FROM workspaces WHERE id = ?",
        (workspace_id,),
    ).fetchone()
    if row:
        return {"id": row["id"], "path_alias": row["path_alias"], "created": False}
    return None


def ensure_workspace_identity(workspace: WorkspaceRecord, expected_workspace_id: str | None) -> None:
    if expected_workspace_id is not None and workspace["id"] != expected_workspace_id:
        raise ValueError("workspace_ambiguous")


def resolve_workspace_alias(
    conn: sqlite3.Connection,
    workspace_path: Path,
    *,
    expected_workspace_id: str | None = None,
    create_if_missing: bool = False,
) -> WorkspaceRecord:
    workspace = resolve_workspace(conn, workspace_path, create_if_missing=create_if_missing)
    ensure_workspace_identity(workspace, expected_workspace_id)
    return workspace


def resolve_workspace(conn: sqlite3.Connection, workspace_path: Path, create_if_missing: bool = True) -> WorkspaceRecord:
    existing = get_workspace(conn, workspace_path)
    if existing is not None:
        return existing

    if not create_if_missing:
        raise ValueError("workspace_attach_failed")

    resolved = workspace_path.resolve()
    workspace_id = workspace_id_for_path(resolved)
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
        session_row = conn.execute(
            "SELECT id FROM sessions WHERE id = ? AND workspace_id = ?",
            (session_id, workspace_id),
        ).fetchone()
        if session_row is None:
            raise ValueError("session_not_found")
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
