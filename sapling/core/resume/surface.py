from __future__ import annotations

from typing import Any, Mapping, Sequence, TypedDict


class ResumeSurface(TypedDict):
    snapshot_id: str
    workspace_id: str
    selected_session_id: str
    resume_reason: str
    task_summary: str
    recommended_next_steps: list[str]
    open_questions: list[str]
    last_active_files: list[str]
    last_active_artifacts: list[str]
    blockers: list[str]
    snapshot_timestamp: str
    workspace_conventions: list[dict[str, Any]]
    routing_hint: dict[str, str] | None


def _list_of_strings(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]


def _truncate_text(value: str, limit: int) -> str:
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "…"


def truncate_resume_surface(surface: ResumeSurface) -> ResumeSurface:
    return {
        **surface,
        "task_summary": _truncate_text(surface["task_summary"], 280),
        "recommended_next_steps": surface["recommended_next_steps"][:3],
        "open_questions": surface["open_questions"][:2],
        "last_active_files": surface["last_active_files"][:3],
        "last_active_artifacts": surface["last_active_artifacts"][:2],
        "workspace_conventions": surface["workspace_conventions"][:2],
        "routing_hint": surface["routing_hint"],
    }


def build_resume_surface(
    snapshot: Mapping[str, object],
    *,
    workspace_conventions: Sequence[Mapping[str, object]] | None = None,
    routing_hint: dict[str, str] | None = None,
) -> ResumeSurface:
    surface: ResumeSurface = {
        "snapshot_id": str(snapshot["snapshot_id"]),
        "workspace_id": str(snapshot["workspace_id"]),
        "selected_session_id": str(snapshot["selected_session_id"]),
        "resume_reason": str(snapshot["resume_reason"]),
        "task_summary": str(snapshot["task_summary"]),
        "recommended_next_steps": _list_of_strings(snapshot["recommended_next_steps"]),
        "open_questions": _list_of_strings(snapshot["open_questions"]),
        "last_active_files": _list_of_strings(snapshot["last_active_files"]),
        "last_active_artifacts": _list_of_strings(snapshot["last_active_artifacts"]),
        "blockers": _list_of_strings(snapshot["blockers"]),
        "snapshot_timestamp": str(snapshot["snapshot_timestamp"]),
        "workspace_conventions": [dict(item) for item in (workspace_conventions or [])],
        "routing_hint": routing_hint,
    }
    return truncate_resume_surface(surface)
