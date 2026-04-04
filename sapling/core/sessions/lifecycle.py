from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from sapling.core.resume.surface import ResumeSurface, build_resume_surface
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_session, create_task, focus_session, get_latest_task, get_resume_snapshot, list_workspace_conventions, resolve_workspace, write_resume_snapshot
from sapling.storage.repositories.resume import SnapshotRecord
from sapling.storage.repositories.sessions import get_session
from sapling.storage.repositories.sessions import SessionStateRecord
from sapling.storage.repositories.workspaces import get_workspace


class SessionStartResult(TypedDict):
    workspace_id: str
    workspace_created: bool
    session_id: str
    session_created: bool
    task_id: str | None
    snapshot_id: str | None


def start_session(workspace_path: Path, title: str, *, reuse_active: bool = False) -> SessionStartResult:
    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    workspace = resolve_workspace(conn, workspace_path)
    session = create_session(conn, workspace["id"], reuse_active=reuse_active)
    task_id: str | None = None
    snapshot_id: str | None = None
    if session["created"]:
        task = create_task(conn, workspace["id"], session["id"], title)
        snapshot = write_resume_snapshot(
            conn,
            workspace_id=workspace["id"],
            session_id=session["id"],
            resume_reason="manual_resume",
            task_summary=title,
            recommended_next_steps=[
                "Run sapling resume to restore the latest snapshot",
                "Run sapling doctor to inspect local bootstrap health",
            ],
            open_questions=[],
            last_active_files=[],
            last_active_artifacts=[],
            blockers=[],
        )
        task_id = task["id"]
        snapshot_id = snapshot["id"]
    else:
        latest_task = get_latest_task(conn, workspace["id"], session["id"])
        latest_snapshot = get_resume_snapshot(conn, workspace["id"], session["id"])
        task_id = latest_task["id"] if latest_task is not None else None
        snapshot_id = latest_snapshot["snapshot_id"] if latest_snapshot is not None else None
    focus_session(conn, workspace["id"], session["id"])
    return {
        "workspace_id": workspace["id"],
        "workspace_created": workspace["created"],
        "session_id": session["id"],
        "session_created": session["created"],
        "task_id": task_id,
        "snapshot_id": snapshot_id,
    }


def load_session(workspace_path: Path, session_id: str) -> SessionStateRecord | None:
    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    workspace = get_workspace(conn, workspace_path)
    if workspace is None:
        return None
    return get_session(conn, workspace["id"], session_id)


def resume_session(workspace_path: Path, session_id: str | None = None) -> ResumeSurface | None:
    db_path = default_db_path(workspace_path)
    if not db_path.exists():
        return None
    conn = open_db(db_path)
    apply_migrations(conn)
    workspace = get_workspace(conn, workspace_path)
    if workspace is None:
        return None
    snapshot = get_resume_snapshot(conn, workspace["id"], session_id)
    if snapshot is None:
        return None
    focus_session(conn, workspace["id"], snapshot["selected_session_id"])
    conventions = [dict(item) for item in list_workspace_conventions(conn, workspace["id"])]
    return build_resume_surface(snapshot, workspace_conventions=conventions)
