from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Mapping, NotRequired, TypedDict

from sapling.core.policy.router import route_task
from sapling.core.resume.surface import LatestPiExecution, ResumeSurface, build_resume_surface
from sapling.core.runtime.pi_runtime import PiRuntimeResult, requires_pi_clarification, run_pi_task
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import complete_runtime_run, create_session, create_task, focus_session, get_latest_task, get_resume_snapshot, get_runtime_run, list_workspace_conventions, resolve_workspace, write_resume_snapshot
from sapling.storage.repositories.sessions import get_session
from sapling.storage.repositories.sessions import SessionStateRecord
from sapling.storage.repositories.workspaces import get_workspace
from sapling.storage.repositories.resume import SnapshotRecord


class SessionStartResult(TypedDict):
    workspace_id: str
    workspace_created: bool
    session_id: str
    session_created: bool
    task_id: str | None
    snapshot_id: str | None


class TaskSubmitResult(TypedDict):
    task_id: str
    decision_id: str
    run_id: str
    selected_mode: str
    selected_runtime: str
    reason_code: str
    confidence: float
    matched_rule_ids: list[str]
    status: str
    outcome_summary: str | None
    blocked_on_user: NotRequired[bool]
    open_questions: NotRequired[list[str]]
    host_brokered_execution: NotRequired[bool]


def _resolve_latest_pi_execution(conn: sqlite3.Connection, snapshot: SnapshotRecord) -> LatestPiExecution | None:
    for artifact_id in snapshot["last_active_artifacts"]:
        run = get_runtime_run(conn, str(artifact_id))
        if run is None or run["selected_runtime"] != "pi":
            continue
        if run["status"] not in {"succeeded", "failed"}:
            continue
        return {
            "run_id": run["id"],
            "status": run["status"],
            "outcome_summary": run["outcome_summary"],
        }
    return None


def _resolve_last_active_files(run: Mapping[str, object]) -> list[str]:
    if run["status"] != "succeeded" or run["selected_runtime"] != "pi":
        return []
    changed_files = run.get("changed_files")
    if not isinstance(changed_files, list):
        return []
    return [str(item) for item in changed_files]


def _build_clarification_questions(task_summary: str) -> list[str]:
    return [
        f"Which workspace file should Sapling change for '{task_summary}'?",
        "What exact text edit should Pi apply?",
    ]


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
    latest_pi_execution = _resolve_latest_pi_execution(conn, snapshot)
    return build_resume_surface(snapshot, workspace_conventions=conventions, latest_pi_execution=latest_pi_execution)


def submit_task(workspace_path: Path, session_id: str, task_summary: str) -> TaskSubmitResult:
    if task_summary.strip() == "":
        raise ValueError("task_summary_required")

    session = load_session(workspace_path, session_id)
    if session is None:
        raise ValueError("session_not_found")

    routed = route_task(workspace_path, session_id, task_summary)
    blockers: list[str] = []
    recommended_next_steps = [f"Run sapling explain {routed['run_id']} to inspect routing and execution details"]
    open_questions: list[str] = []
    pi_result: PiRuntimeResult | None = None

    if routed["selected_runtime"] == "pi":
        if requires_pi_clarification(task_summary):
            open_questions = _build_clarification_questions(task_summary)
            blockers.append("Waiting for user clarification before Pi execution starts")
            recommended_next_steps.append("Resubmit this task with one file path and one explicit text edit")
            conn = open_db(default_db_path(workspace_path))
            apply_migrations(conn)
            _ = complete_runtime_run(conn, routed["run_id"], "blocked_on_user", outcome_summary="clarification_required")
        else:
            try:
                pi_result = run_pi_task(workspace_path, routed["run_id"])
            except ValueError as error:
                blockers.append(f"Execution failed with {error}")
                recommended_next_steps.append("Inspect the bridge/runtime guardrails before retrying this task")
    else:
        blockers.append(f"Execution not started because routed runtime is {routed['selected_runtime']}")
        recommended_next_steps.append("Review the routed mode before adding a non-Pi execution path")

    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    workspace = get_workspace(conn, workspace_path)
    if workspace is None:
        raise ValueError("workspace_attach_failed")
    run = get_runtime_run(conn, routed["run_id"])
    if run is None:
        raise ValueError("run_not_found")
    if run["status"] == "succeeded" and run["selected_runtime"] == "pi":
        _ = __import__("sapling.core.learning.distill", fromlist=["distill_outcome"]).distill_outcome(conn, workspace["id"])
    _ = write_resume_snapshot(
        conn,
        workspace_id=workspace["id"],
        session_id=session_id,
        resume_reason="blocked_on_user" if open_questions else "manual_resume",
        task_summary=task_summary,
        recommended_next_steps=recommended_next_steps,
        open_questions=open_questions,
        last_active_files=_resolve_last_active_files(run),
        last_active_artifacts=[routed["run_id"]],
        blockers=blockers,
    )
    result: TaskSubmitResult = {
        **routed,
        "status": run["status"],
        "outcome_summary": run["outcome_summary"],
    }
    if open_questions:
        result["blocked_on_user"] = True
        result["open_questions"] = open_questions
    if pi_result is not None:
        result["host_brokered_execution"] = bool(pi_result["host_brokered_execution"])
    return result
