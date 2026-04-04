from __future__ import annotations

from typing import Any

from sapling.storage.repositories import create_candidate_skill, list_candidate_skills


def distill_outcome(conn: Any, workspace_id: str) -> dict[str, object]:
    fallback_approvals = conn.execute(
        "SELECT COUNT(*) AS count FROM events WHERE workspace_id = ? AND event_type = 'fallback_approved'",
        (workspace_id,),
    ).fetchone()["count"]
    if fallback_approvals < 2:
        return {"created": False, "candidate_id": None}

    existing = list_candidate_skills(conn, workspace_id, ["candidate", "review_pending", "promoted"])
    for candidate in existing:
        if candidate["title"] == "Explicit fallback approval flow":
            return {"created": False, "candidate_id": candidate["id"]}

    candidate = create_candidate_skill(
        conn,
        workspace_id,
        "Explicit fallback approval flow",
        "candidate",
        0.65,
        fallback_approvals,
        summary="Pattern distilled from approved fallback events.",
    )
    return {"created": True, "candidate_id": candidate["id"]}
