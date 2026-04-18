from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import get_routing_decision, resolve_decision_id_for_run, resolve_run_id_for_decision, resolve_workspace


class ExplainResult(TypedDict):
    decision_id: str
    run_id: str | None
    reason_code: str
    short_reason: str
    matched_rule_ids: list[str]
    confidence: float


_SHORT_REASON_MAP = {
    "simple_task_low_risk": "Default lightweight path was selected because the task is low-risk.",
    "history_supports_default": "Default path was selected because prior workspace context supports it.",
    "complexity_requires_escalation": "Grove escalation was selected because the task is high-complexity.",
    "host_fallback_required": "Host fallback was selected because sidecar execution could not proceed.",
}


def explain_decision(
    workspace_path: Path,
    *,
    decision_id: str | None = None,
    run_id: str | None = None,
) -> ExplainResult:
    if decision_id is None and run_id is None:
        raise ValueError("explain_target_required")
    if decision_id is not None and run_id is not None:
        raise ValueError("explain_target_conflict")

    db_path = default_db_path(workspace_path)
    if not db_path.exists():
        raise ValueError("workspace_not_found")

    conn = open_db(db_path)
    apply_migrations(conn)
    try:
        workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
    except ValueError as error:
        if str(error) == "workspace_attach_failed":
            raise ValueError("workspace_not_found") from error
        raise
    if run_id is not None:
        resolved = resolve_decision_id_for_run(conn, run_id)
        if resolved is None:
            raise ValueError("run_not_found")
        decision_id = resolved
    assert decision_id is not None
    decision = get_routing_decision(conn, decision_id)
    if decision is None or decision["workspace_id"] != workspace["id"]:
        if run_id is not None:
            raise ValueError("run_not_resolved")
        raise ValueError("decision_not_found")
    if run_id is None:
        run_id = resolve_run_id_for_decision(conn, decision_id)
        if run_id is None:
            raise ValueError("decision_not_explainable")
    return {
        "decision_id": decision["id"],
        "run_id": run_id,
        "reason_code": decision["reason_code"],
        "short_reason": _SHORT_REASON_MAP.get(decision["reason_code"], decision["reason_code"]),
        "matched_rule_ids": decision["matched_rule_ids"],
        "confidence": decision["confidence"],
    }
