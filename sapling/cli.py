from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping

from sapling.config.loader import load_settings
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import (
    create_session,
    create_task,
    get_resume_snapshot,
    resolve_workspace,
    write_resume_snapshot,
)


def _json(data: Mapping[str, Any]) -> None:
    print(json.dumps(dict(data), ensure_ascii=False, indent=2))


def _workspace_path(raw: str | None) -> Path:
    return Path(raw).resolve() if raw else Path.cwd().resolve()


def command_start(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    workspace = resolve_workspace(conn, workspace_path)
    session = create_session(conn, workspace["id"], reuse_active=args.reuse_active)
    task = create_task(conn, workspace["id"], session["id"], args.title)
    snapshot = write_resume_snapshot(
        conn,
        workspace_id=workspace["id"],
        session_id=session["id"],
        resume_reason="manual_resume",
        task_summary=args.title,
        recommended_next_steps=[
            "Run sapling resume to restore the latest snapshot",
            "Run sapling doctor to inspect local bootstrap health",
        ],
        open_questions=[],
        last_active_files=[],
        last_active_artifacts=[],
        blockers=[],
    )
    _json(
        {
            "workspace_id": workspace["id"],
            "workspace_created": workspace["created"],
            "session_id": session["id"],
            "session_created": session["created"],
            "task_id": task["id"],
            "snapshot_id": snapshot["id"],
        }
    )
    return 0


def command_resume(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    workspace = resolve_workspace(conn, workspace_path)
    snapshot = get_resume_snapshot(conn, workspace["id"], args.session_id)
    if snapshot is None:
        _json({"error": "resume_not_available", "workspace_id": workspace["id"]})
        return 1
    _json(snapshot)
    return 0


def command_doctor(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    db_path = default_db_path(workspace_path)
    settings = load_settings()
    conn = open_db(db_path)
    apply_migrations(conn)
    migration_count = conn.execute("SELECT COUNT(*) AS count FROM schema_migrations").fetchone()["count"]
    _json(
        {
            "db_status": "ok" if db_path.exists() else "error",
            "config_status": "ok" if settings else "error",
            "bridge_status": "ok",
            "migration_status": "ok" if migration_count > 0 else "error",
            "ok": bool(db_path.exists() and settings and migration_count > 0),
        }
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sapling")
    subparsers = parser.add_subparsers(dest="command", required=True)

    start = subparsers.add_parser("start")
    start.add_argument("--workspace")
    start.add_argument("--title", default="Bootstrap Sapling workspace")
    start.add_argument("--reuse-active", action="store_true")
    start.set_defaults(func=command_start)

    resume = subparsers.add_parser("resume")
    resume.add_argument("--workspace")
    resume.add_argument("--session-id")
    resume.set_defaults(func=command_resume)

    doctor = subparsers.add_parser("doctor")
    doctor.add_argument("--workspace")
    doctor.set_defaults(func=command_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
