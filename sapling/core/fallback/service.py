from __future__ import annotations

from typing import Any

from sapling.storage.repositories import list_fallback_events as repo_list_fallback_events
from sapling.storage.repositories import respond_fallback_event


ALLOWED_FALLBACK_STATUSES = {"pending", "approved", "rejected", "resolved"}


def list_fallback_events(conn: Any, workspace_id: str, statuses: list[str] | None = None) -> list[dict[str, object]]:
    if statuses is not None and any(not isinstance(status, str) for status in statuses):
        raise ValueError("invalid_fallback_filter")
    if statuses is not None and any(status not in ALLOWED_FALLBACK_STATUSES for status in statuses):
        raise ValueError("invalid_fallback_filter")
    items = repo_list_fallback_events(conn, workspace_id, statuses)
    return [
        {
            "event_id": item["id"],
            "event_type": item["event_type"],
            "reason_code": item["reason_code"],
            "status": item["status"],
            "decision_id": item["decision_id"],
        }
        for item in items
    ]


def respond_to_fallback(conn: Any, workspace_id: str, event_id: str, user_action: str) -> dict[str, object]:
    updated = respond_fallback_event(conn, workspace_id, event_id, user_action)
    return {
        "event_id": updated["id"],
        "status": updated["status"],
        "next_action": updated["next_action"],
    }
