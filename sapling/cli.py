from __future__ import annotations

import argparse
from importlib import import_module
import json
from pathlib import Path
from typing import Any, Mapping

from .core.sessions.lifecycle import resume_session, start_session, submit_task
from .storage import apply_migrations, default_db_path, open_db
from .storage.repositories import (
    create_checkpoint,
    focus_session,
    pin_primary_session,
    resolve_workspace,
)


def _json(data: Mapping[str, Any]) -> None:
    print(json.dumps(dict(data), ensure_ascii=False, indent=2))


def _workspace_path(raw: str | None) -> Path:
    return Path(raw).resolve() if raw else Path.cwd().resolve()


def _error_payload(code: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code}}


def _value_error_payload(error: ValueError) -> dict[str, dict[str, str]]:
    return _error_payload(str(error))


def _open_attached_workspace(workspace_path: Path, *, missing_code: str = "workspace_not_found") -> tuple[Any, Mapping[str, Any]]:
    db_path = default_db_path(workspace_path)
    if not db_path.exists():
        raise ValueError(missing_code)

    conn = open_db(db_path)
    apply_migrations(conn)
    try:
        workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
    except ValueError as error:
        if str(error) == "workspace_attach_failed":
            raise ValueError(missing_code) from error
        raise
    return conn, workspace


def command_start(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    _json(start_session(workspace_path, args.title, reuse_active=args.reuse_active))
    return 0


def command_resume(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    snapshot = resume_session(workspace_path, args.session_id)
    if snapshot is None:
        _json(_error_payload("resume_not_available"))
        return 1
    _json(snapshot)
    return 0


def command_focus(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    try:
        conn, workspace = _open_attached_workspace(workspace_path)
        focus_session(conn, workspace["id"], args.session_id)
    except ValueError as error:
        _json(_value_error_payload(error))
        return 1
    _json({"workspace_id": workspace["id"], "session_id": args.session_id, "focused": True})
    return 0


def command_pin_primary(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    try:
        conn, workspace = _open_attached_workspace(workspace_path)
        pin_primary_session(conn, workspace["id"], args.session_id, args.action)
    except ValueError as error:
        _json(_value_error_payload(error))
        return 1
    _json({"workspace_id": workspace["id"], "session_id": args.session_id, "pinned": args.action == "set"})
    return 0


def command_checkpoint(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    try:
        conn, workspace = _open_attached_workspace(workspace_path)
        checkpoint = create_checkpoint(conn, workspace["id"], args.session_id, args.reason, args.note)
    except ValueError as error:
        _json(_value_error_payload(error))
        return 1
    _json({"workspace_id": workspace["id"], "session_id": args.session_id, "checkpoint_id": checkpoint["id"], "snapshot_id": checkpoint["snapshot_id"]})
    return 0


def command_doctor(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    report = import_module("sapling.core.observability.health_report").build_health_report(workspace_path)
    _json(report)
    return 0


def command_explain(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    try:
        explained = import_module("sapling.core.policy.explain").explain_decision(workspace_path, run_id=args.run_id)
    except ValueError as error:
        _json(_value_error_payload(error))
        return 1
    _json(explained)
    return 0


def command_submit(args: argparse.Namespace) -> int:
    workspace_path = _workspace_path(args.workspace)
    try:
        submitted = submit_task(workspace_path, args.session_id, args.task_summary)
    except ValueError as error:
        _json(_value_error_payload(error))
        return 1
    _json(submitted)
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

    focus = subparsers.add_parser("focus")
    focus.add_argument("--workspace")
    focus.add_argument("--session-id", required=True)
    focus.set_defaults(func=command_focus)

    pin_primary = subparsers.add_parser("pin-primary")
    pin_primary.add_argument("--workspace")
    pin_primary.add_argument("--session-id")
    pin_primary.add_argument("--action", choices=["set", "clear"], required=True)
    pin_primary.set_defaults(func=command_pin_primary)

    checkpoint = subparsers.add_parser("checkpoint")
    checkpoint.add_argument("--workspace")
    checkpoint.add_argument("--session-id", required=True)
    checkpoint.add_argument("--reason", required=True)
    checkpoint.add_argument("--note")
    checkpoint.set_defaults(func=command_checkpoint)

    doctor = subparsers.add_parser("doctor")
    doctor.add_argument("--workspace")
    doctor.set_defaults(func=command_doctor)

    explain = subparsers.add_parser("explain")
    explain.add_argument("run_id")
    explain.add_argument("--workspace")
    explain.set_defaults(func=command_explain)

    submit = subparsers.add_parser("submit")
    submit.add_argument("task_summary")
    submit.add_argument("--workspace")
    submit.add_argument("--session-id", required=True)
    submit.set_defaults(func=command_submit)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
