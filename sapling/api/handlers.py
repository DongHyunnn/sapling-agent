from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Any, Mapping

from sapling.config.loader import load_settings
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import (
    create_checkpoint,
    create_session,
    create_task,
    focus_session,
    get_resume_snapshot,
    pin_primary_session,
    resolve_workspace,
    write_resume_snapshot,
)
from sapling.storage.repositories.workspaces import WorkspaceRecord, workspace_id_for_path

from .protocol import ProtocolError, build_error, build_success, validate_envelope


def _workspace_path_from_ref(
    workspace_ref: Mapping[str, Any] | None,
    workspace_root: Path | None,
    *,
    allow_implicit: bool,
) -> Path:
    if workspace_ref and workspace_ref.get("workspace_id") and workspace_root is not None:
        return workspace_root.resolve()
    if workspace_ref and workspace_ref.get("path_alias"):
        return Path(str(workspace_ref["path_alias"])).resolve()
    if allow_implicit and workspace_root is not None:
        return workspace_root.resolve()
    raise ProtocolError("workspace_ambiguous", "workspace_ref.path_alias is required for this request")


def _prevalidate_workspace_ref_for_creation(workspace_ref: Mapping[str, Any] | None, workspace_root: Path | None) -> None:
    if workspace_ref is None:
        return
    expected_workspace_id = workspace_ref.get("workspace_id")
    if expected_workspace_id is None:
        return
    if workspace_root is not None:
        actual_workspace_id = workspace_id_for_path(workspace_root.resolve())
    elif workspace_ref.get("path_alias") is not None:
        actual_workspace_id = workspace_id_for_path(Path(str(workspace_ref["path_alias"])).resolve())
    else:
        return
    if str(expected_workspace_id) != actual_workspace_id:
        raise ProtocolError("workspace_ambiguous", "workspace_ref fields disagree")


def _effective_workspace_ref(envelope: Mapping[str, Any]) -> Mapping[str, Any] | None:
    merged: dict[str, Any] = {}
    envelope_workspace_ref = envelope.get("workspace_ref")
    if isinstance(envelope_workspace_ref, Mapping):
        merged.update(dict(envelope_workspace_ref))
    payload = envelope.get("payload")
    if isinstance(payload, Mapping):
        payload_workspace_ref = payload.get("workspace_ref")
        if isinstance(payload_workspace_ref, Mapping):
            for key, value in payload_workspace_ref.items():
                merged[key] = value
    return merged or None


def _open_workspace_conn(
    workspace_ref: Mapping[str, Any] | None,
    workspace_root: Path | None,
    *,
    allow_implicit: bool,
    create_db: bool,
) -> tuple[Path, Any]:
    workspace_path = _workspace_path_from_ref(workspace_ref, workspace_root, allow_implicit=allow_implicit)
    db_path = default_db_path(workspace_path)
    if not create_db and not db_path.exists():
        raise ProtocolError("workspace_not_found", "workspace state does not exist")
    conn = open_db(db_path)
    apply_migrations(conn)
    return workspace_path, conn


def _resolve_workspace_for_request(
    conn: Any,
    workspace_path: Path,
    workspace_ref: Mapping[str, Any] | None,
    *,
    create_if_missing: bool,
    mismatch_code: str,
) -> WorkspaceRecord:
    expected_workspace_id = str(workspace_ref.get("workspace_id")) if workspace_ref and workspace_ref.get("workspace_id") is not None else None
    workspace = resolve_workspace(conn, workspace_path, create_if_missing=create_if_missing)
    if expected_workspace_id is not None and workspace["id"] != expected_workspace_id:
        raise ProtocolError(mismatch_code, mismatch_code)
    return workspace


def handle_envelope(envelope: Mapping[str, Any], workspace_root: Path | None = None) -> dict[str, Any]:
    workspace_ref = _effective_workspace_ref(envelope)
    session_id = envelope.get("session_id")
    try:
        validate_envelope(envelope)
        request_type = str(envelope["type"])
        payload = envelope["payload"]

        if request_type in {"fallback.get", "decision.explain", "fallback.respond", "candidates.list", "candidates.review"}:
            if request_type == "fallback.get":
                return build_success(envelope, {"items": []}, workspace_ref=workspace_ref, session_id=None)
            if request_type == "candidates.list":
                return build_success(envelope, {"items": []}, workspace_ref=workspace_ref, session_id=None)
            if request_type == "decision.explain":
                decision_id = payload.get("decision_id")
                run_id = payload.get("run_id")
                if decision_id and run_id:
                    raise ProtocolError("explain_target_conflict", "provide only one explain target")
                if not decision_id and not run_id:
                    raise ProtocolError("explain_target_required", "decision_id or run_id is required")
                if decision_id:
                    raise ProtocolError("decision_not_found", "decision_not_found")
                raise ProtocolError("run_not_found", "run_not_found")
            if request_type == "fallback.respond":
                user_action = payload.get("user_action")
                if user_action not in {"approve", "reject"}:
                    raise ProtocolError("invalid_user_action", "invalid_user_action")
                raise ProtocolError("fallback_not_found", "fallback_not_found")
            if request_type == "candidates.review":
                action = payload.get("action")
                if action not in {"promote", "dismiss", "defer"}:
                    raise ProtocolError("invalid_candidate_action", "invalid_candidate_action")
                raise ProtocolError("candidate_not_found", "candidate_not_found")

        if request_type == "doctor.get":
            try:
                target_path = _workspace_path_from_ref(workspace_ref, workspace_root, allow_implicit=False)
                db_path = default_db_path(target_path)
                if not db_path.exists():
                    raise ProtocolError("doctor_not_available", "workspace state does not exist")
                conn = open_db(db_path)
                migration_count = conn.execute("SELECT COUNT(*) AS count FROM schema_migrations").fetchone()["count"]
                settings = load_settings()
                return build_success(
                    envelope,
                    {
                        "db_status": "ok",
                        "config_status": "ok" if settings else "error",
                        "bridge_status": "ok",
                        "migration_status": "ok" if migration_count > 0 else "error",
                        "ok": bool(settings and migration_count > 0),
                    },
                    workspace_ref={"path_alias": str(target_path)},
                    session_id=None,
                )
            except (ProtocolError, sqlite3.OperationalError):
                raise ProtocolError("doctor_not_available", "doctor_not_available")

        if request_type == "session.start":
            workspace_attach = payload.get("workspace_attach", "create_if_missing")
            session_attach = payload.get("session_attach", "new_session")

            if workspace_attach not in {"create_if_missing", "attach_only"}:
                raise ProtocolError("workspace_attach_failed", "invalid workspace_attach")
            if session_attach not in {"new_session", "reuse_active"}:
                raise ProtocolError("session_start_not_allowed", "invalid session_attach")
            if workspace_attach == "create_if_missing":
                _prevalidate_workspace_ref_for_creation(workspace_ref, workspace_root)

            workspace_path, conn = _open_workspace_conn(
                workspace_ref,
                workspace_root,
                allow_implicit=True,
                create_db=workspace_attach == "create_if_missing",
            )

            workspace = _resolve_workspace_for_request(
                conn,
                workspace_path,
                workspace_ref,
                create_if_missing=workspace_attach == "create_if_missing",
                mismatch_code="workspace_ambiguous",
            )
            reused = session_attach == "reuse_active"
            session = create_session(conn, workspace["id"], reuse_active=reused)
            if session["created"]:
                task = create_task(conn, workspace["id"], session["id"], "Bootstrap Sapling workspace")
                write_resume_snapshot(
                    conn,
                    workspace_id=workspace["id"],
                    session_id=session["id"],
                    resume_reason="manual_resume",
                    task_summary=task["title"],
                    recommended_next_steps=[
                        "Run sapling resume to restore the latest snapshot",
                        "Run sapling doctor to inspect local bootstrap health",
                    ],
                )
                focus_session(conn, workspace["id"], session["id"])
            return build_success(
                envelope,
                {
                    "workspace_ref": {"workspace_id": workspace["id"], "path_alias": workspace["path_alias"]},
                    "session_id": session["id"],
                    "workspace_created": workspace["created"],
                    "session_created": session["created"],
                },
                workspace_ref={"workspace_id": workspace["id"], "path_alias": workspace["path_alias"]},
                session_id=session["id"],
            )

        if request_type == "resume.get":
            workspace_path, conn = _open_workspace_conn(workspace_ref, workspace_root, allow_implicit=False, create_db=False)
            workspace = _resolve_workspace_for_request(
                conn,
                workspace_path,
                workspace_ref,
                create_if_missing=False,
                mismatch_code="workspace_ambiguous",
            )
            resume_reason = payload.get("resume_reason")
            if resume_reason not in {"reopen", "manual_resume", "checkpoint_resume", "crash_recovery"}:
                raise ProtocolError("invalid_resume_reason", "invalid resume_reason")
            requested_session_id = payload.get("session_id") or session_id
            snapshot = get_resume_snapshot(conn, workspace["id"], requested_session_id)
            if snapshot is None:
                code = "resume_not_available"
                if requested_session_id:
                    session_row = conn.execute(
                        "SELECT id FROM sessions WHERE id = ? AND workspace_id = ?",
                        (requested_session_id, workspace["id"]),
                    ).fetchone()
                    code = "session_not_found" if session_row is None else "resume_not_available"
                raise ProtocolError(code, f"{code} for workspace {workspace['id']}")
            selected_session_id = snapshot["selected_session_id"]
            exported_snapshot = dict(snapshot)
            exported_snapshot.pop("selected_session_id", None)
            return build_success(
                envelope,
                {"snapshot": exported_snapshot, "selected_session_id": selected_session_id},
                workspace_ref={"workspace_id": workspace["id"], "path_alias": workspace["path_alias"]},
                session_id=str(requested_session_id) if requested_session_id is not None else selected_session_id,
            )

        if request_type == "session.focus":
            workspace_path, conn = _open_workspace_conn(workspace_ref, workspace_root, allow_implicit=False, create_db=False)
            payload_workspace_id = str(payload.get("workspace_id")) if payload.get("workspace_id") is not None else None
            lookup_workspace_ref = dict(workspace_ref) if isinstance(workspace_ref, Mapping) else None
            if lookup_workspace_ref is not None and payload_workspace_id is not None:
                lookup_workspace_ref.pop("workspace_id", None)
            workspace = _resolve_workspace_for_request(
                conn,
                workspace_path,
                lookup_workspace_ref,
                create_if_missing=False,
                mismatch_code="workspace_not_found",
            )
            target_session_value = payload.get("session_id")
            if target_session_value is None:
                raise ProtocolError("session_not_found", "session_id is required")
            target_session = str(target_session_value)
            if payload.get("focused_at") is None:
                raise ProtocolError("focus_not_allowed", "focused_at is required")
            if payload_workspace_id is None:
                raise ProtocolError("workspace_not_found", "workspace_id is required")
            if payload_workspace_id is not None and workspace["id"] != payload_workspace_id:
                raise ProtocolError("workspace_not_found", "workspace_not_found")
            focus_session(conn, workspace["id"], target_session, payload.get("focused_at"))
            return build_success(
                envelope,
                {"workspace_id": workspace["id"], "session_id": target_session, "focused": True},
                workspace_ref={"workspace_id": workspace["id"], "path_alias": workspace["path_alias"]},
                session_id=target_session,
            )

        if request_type == "workspace.pin_primary":
            workspace_path, conn = _open_workspace_conn(workspace_ref, workspace_root, allow_implicit=False, create_db=False)
            payload_workspace_id = str(payload.get("workspace_id")) if payload.get("workspace_id") is not None else None
            lookup_workspace_ref = dict(workspace_ref) if isinstance(workspace_ref, Mapping) else None
            if lookup_workspace_ref is not None and payload_workspace_id is not None:
                lookup_workspace_ref.pop("workspace_id", None)
            workspace = _resolve_workspace_for_request(
                conn,
                workspace_path,
                lookup_workspace_ref,
                create_if_missing=False,
                mismatch_code="workspace_not_found",
            )
            if payload_workspace_id is not None and workspace["id"] != payload_workspace_id:
                raise ProtocolError("workspace_not_found", "workspace_not_found")
            action = payload.get("action")
            if action not in {"set", "clear"}:
                raise ProtocolError("pin_not_allowed", "invalid pin action")
            if payload_workspace_id is None:
                raise ProtocolError("workspace_not_found", "workspace_id is required")
            target_session = payload.get("session_id")
            pin_primary_session(conn, workspace["id"], target_session, action)
            return build_success(
                envelope,
                {"workspace_id": workspace["id"], "session_id": target_session, "pinned": action == "set"},
                workspace_ref={"workspace_id": workspace["id"], "path_alias": workspace["path_alias"]},
                session_id=target_session if action == "set" else None,
            )

        if request_type == "checkpoint.create":
            workspace_path, conn = _open_workspace_conn(workspace_ref, workspace_root, allow_implicit=False, create_db=False)
            workspace = _resolve_workspace_for_request(
                conn,
                workspace_path,
                workspace_ref,
                create_if_missing=False,
                mismatch_code="checkpoint_not_allowed",
            )
            target_session = str(session_id or "")
            if not target_session:
                raise ProtocolError("session_not_active", "session_id is required in envelope for checkpoint.create")
            reason = payload.get("reason")
            if reason is None or str(reason).strip() == "":
                raise ProtocolError("checkpoint_not_allowed", "reason is required")
            checkpoint = create_checkpoint(conn, workspace["id"], target_session, str(reason), payload.get("note"))
            return build_success(
                envelope,
                {"checkpoint_id": checkpoint["id"], "snapshot_id": checkpoint["snapshot_id"]},
                workspace_ref={"workspace_id": workspace["id"], "path_alias": workspace["path_alias"]},
                session_id=target_session,
            )

        raise ProtocolError("unsupported_request_type", f"unsupported request type: {request_type}")
    except ProtocolError as error:
        payload = envelope.get("payload")
        if (
            envelope.get("type") == "session.start"
            and isinstance(payload, Mapping)
            and payload.get("workspace_attach") == "attach_only"
            and error.code == "workspace_not_found"
        ):
            error = ProtocolError("workspace_attach_failed", "workspace_attach_failed")
        return build_error(envelope, error, workspace_ref=workspace_ref if isinstance(workspace_ref, Mapping) else None, session_id=str(session_id) if session_id is not None else None)
    except ValueError as error:
        code = str(error)
        if envelope.get("type") == "resume.get" and code == "workspace_attach_failed":
            code = "workspace_not_found"
        if envelope.get("type") in {"session.focus", "workspace.pin_primary"} and code == "workspace_attach_failed":
            code = "workspace_not_found"
        if envelope.get("type") == "checkpoint.create" and code == "workspace_attach_failed":
            code = "checkpoint_not_allowed"
        if envelope.get("type") == "doctor.get" and code == "workspace_attach_failed":
            code = "doctor_not_available"
        return build_error(envelope, ProtocolError(code, code), workspace_ref=workspace_ref if isinstance(workspace_ref, Mapping) else None, session_id=str(session_id) if session_id is not None else None)
    except sqlite3.OperationalError:
        code = "doctor_not_available" if envelope.get("type") == "doctor.get" else "workspace_not_found"
        return build_error(envelope, ProtocolError(code, code), workspace_ref=workspace_ref if isinstance(workspace_ref, Mapping) else None, session_id=str(session_id) if session_id is not None else None)
