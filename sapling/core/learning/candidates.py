from __future__ import annotations

from typing import Any

from sapling.storage.repositories import list_candidate_skills, review_candidate_skill


ALLOWED_CANDIDATE_STATUSES = {"candidate", "review_pending", "promoted", "dismissed", "stale"}
ACTIVE_REVIEW_QUEUE_STATUSES = ["candidate", "review_pending"]
MAX_VISIBLE_REVIEW_CANDIDATES = 10


def list_candidates(conn: Any, workspace_id: str, statuses: list[str] | None = None) -> list[dict[str, object]]:
    if statuses is not None and any(not isinstance(status, str) for status in statuses):
        raise ValueError("invalid_candidate_filter")
    if statuses is not None and any(status not in ALLOWED_CANDIDATE_STATUSES for status in statuses):
        raise ValueError("invalid_candidate_filter")
    effective_statuses = ACTIVE_REVIEW_QUEUE_STATUSES if statuses is None else statuses
    items = list_candidate_skills(conn, workspace_id, effective_statuses)
    if statuses is None:
        items = items[:MAX_VISIBLE_REVIEW_CANDIDATES]
    return [
        {
            "candidate_id": item["id"],
            "title": item["title"],
            "status": item["status"],
            "confidence": item["confidence"],
            "occurrence_count": item["occurrence_count"],
            "revision": item["revision"],
        }
        for item in items
    ]


def review_candidate(
    conn: Any,
    workspace_id: str,
    candidate_id: str,
    action: str,
    revision: int,
    note: str | None = None,
) -> dict[str, object]:
    if action == "promote" and note is None:
        raise ValueError("invalid_candidate_action")
    updated = review_candidate_skill(conn, workspace_id, candidate_id, action, revision, note=note)
    return {
        "candidate_id": updated["id"],
        "new_status": updated["status"],
    }
