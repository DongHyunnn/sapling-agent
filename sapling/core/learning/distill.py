from __future__ import annotations

from typing import Any

from sapling.core.learning.rule_miner import propose_successful_pi_outcome_learning
from sapling.storage.repositories import (
    create_candidate_skill,
    list_candidate_skills,
    list_workspace_conventions,
    upsert_workspace_convention,
    upsert_candidate_skill,
)


_REAL_SUCCESSFUL_PI_RUNS_WHERE = """
FROM runtime_runs rr
JOIN routing_decisions rd ON rd.id = rr.decision_id
WHERE rr.workspace_id = ?
  AND rr.status = 'succeeded'
  AND rr.selected_runtime = 'pi'
  AND rr.changed_files != '[]'
  AND rd.selected_mode IN ('seed', 'sapling')
  AND rd.reason_code IN ('simple_task_low_risk', 'history_supports_default')
"""


def distill_outcome(conn: Any, workspace_id: str) -> dict[str, object]:
    created = False
    created_candidate_id: str | None = None

    fallback_approvals = conn.execute(
        "SELECT COUNT(*) AS count FROM events WHERE workspace_id = ? AND event_type = 'fallback_approved'",
        (workspace_id,),
    ).fetchone()["count"]
    existing = list_candidate_skills(conn, workspace_id)
    if fallback_approvals >= 2:
        existing_fallback = next(
            (candidate for candidate in existing if candidate["title"] == "Explicit fallback approval flow"),
            None,
        )
        if existing_fallback is None:
            candidate = create_candidate_skill(
                conn,
                workspace_id,
                "Explicit fallback approval flow",
                "candidate",
                0.65,
                fallback_approvals,
                summary="Pattern distilled from approved fallback events.",
            )
            created = True
            created_candidate_id = candidate["id"]
        else:
            created_candidate_id = existing_fallback["id"]

    successful_pi_runs = conn.execute(
        f"""
        SELECT COUNT(*) AS count
        {_REAL_SUCCESSFUL_PI_RUNS_WHERE}
        """,
        (workspace_id,),
    ).fetchone()["count"]
    if successful_pi_runs >= 2:
        mined = propose_successful_pi_outcome_learning(evidence_count=successful_pi_runs)
        evidence_rows = conn.execute(
            f"""
            SELECT rr.id, rr.session_id
            {_REAL_SUCCESSFUL_PI_RUNS_WHERE}
            ORDER BY rr.created_at ASC, rr.id ASC
            """,
            (workspace_id,),
        ).fetchall()
        evidence_ids = [str(row["id"]) for row in evidence_rows]
        source_session_ids = sorted({str(row["session_id"]) for row in evidence_rows})
        conventions = list_workspace_conventions(conn, workspace_id)
        existing_convention = next((item for item in conventions if item["key"] == mined["convention_key"]), None)
        current_timestamp = conn.execute("SELECT CURRENT_TIMESTAMP").fetchone()[0]
        upsert_workspace_convention(
            conn,
            workspace_id,
            mined["convention_key"],
            mined["convention_statement"],
            mined["convention_status"],
            mined["confidence"],
            successful_pi_runs,
            current_timestamp,
            source_session_ids=source_session_ids,
            tags=["learning", "pi"],
        )
        if (
            existing_convention is None
            or existing_convention["evidence_count"] != successful_pi_runs
            or existing_convention["confidence"] != mined["confidence"]
            or existing_convention["status"] != mined["convention_status"]
        ):
            created = True
        previous_candidate = next((candidate for candidate in existing if candidate["title"] == mined["candidate"]["title"]), None)
        candidate = upsert_candidate_skill(
            conn,
            workspace_id,
            str(mined["candidate"]["title"]),
            str(mined["candidate"]["status"]),
            float(mined["candidate"]["confidence"]),
            int(mined["candidate"]["occurrence_count"]),
            summary=str(mined["candidate"]["summary"]),
            evidence_ids=evidence_ids,
            source_session_ids=source_session_ids,
        )
        if (
            previous_candidate is None
            or previous_candidate["occurrence_count"] != candidate["occurrence_count"]
            or previous_candidate["confidence"] != candidate["confidence"]
            or previous_candidate["revision"] != candidate["revision"]
        ):
            created = True
        created_candidate_id = candidate["id"]

    return {"created": created, "candidate_id": created_candidate_id}
