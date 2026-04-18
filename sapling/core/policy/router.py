from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from sapling.config.loader import load_settings, load_static_rule_ids
from sapling.core.context.canopy_compiler import compile_canopy
from sapling.core.learning.rule_miner import SUCCESSFUL_PI_CONVENTION_KEY, SUCCESSFUL_PI_RULE_ID
from .scoring import RequestClassification, RequestScore, classify_request, score_request
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_routing_decision, create_runtime_run, create_task, get_runtime_run, list_workspace_conventions, resolve_workspace


class RoutingResult(TypedDict):
    task_id: str
    decision_id: str
    run_id: str
    selected_mode: str
    selected_runtime: str
    reason_code: str
    confidence: float
    matched_rule_ids: list[str]


class RuntimeSelection(TypedDict):
    selected_mode: str
    selected_runtime: str
    reason_code: str
    confidence: float
    matched_rule_ids: list[str]
    considered_paths: list[str]
    requires_ack: bool


def select_runtime(
    classification: RequestClassification,
    score: RequestScore,
    *,
    has_history: bool,
    static_rule_ids: list[str],
) -> RuntimeSelection:
    if classification["requires_escalation"]:
        return {
            "selected_mode": "grove",
            "selected_runtime": "omo",
            "reason_code": "complexity_requires_escalation",
            "confidence": score["complexity_score"],
            "matched_rule_ids": static_rule_ids,
            "considered_paths": ["seed", "sapling", "grove"],
            "requires_ack": False,
        }

    settings = load_settings()
    default_mode = settings.get("routing", {}).get("routing", {}).get("default_mode", "sapling")
    reason_code = "history_supports_default" if has_history else "simple_task_low_risk"
    selected_mode = "seed" if default_mode == "seed" and not has_history else str(default_mode)
    return {
        "selected_mode": selected_mode,
        "selected_runtime": "pi",
        "reason_code": reason_code,
        "confidence": 0.8 if has_history else 0.7,
        "matched_rule_ids": static_rule_ids,
        "considered_paths": ["seed", "sapling", "grove"],
        "requires_ack": False,
    }


def route_task(workspace_path: Path, session_id: str, task_summary: str) -> RoutingResult:
    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
    canopy = compile_canopy(workspace_path, session_id)
    has_history = canopy["resume_surface"] is not None
    classification = classify_request(task_summary)
    score = score_request(classification, has_history)
    selection = select_runtime(
        classification,
        score,
        has_history=has_history,
        static_rule_ids=load_static_rule_ids(),
    )
    matched_rule_ids = list(selection["matched_rule_ids"])
    learned_conventions = list_workspace_conventions(conn, workspace["id"])
    if (
        selection["selected_runtime"] == "pi"
        and not classification["requires_escalation"]
        and any(
            item["key"] == SUCCESSFUL_PI_CONVENTION_KEY and item["status"] in {"observed", "candidate", "durable"}
            for item in learned_conventions
        )
        and SUCCESSFUL_PI_RULE_ID not in matched_rule_ids
    ):
        matched_rule_ids.append(SUCCESSFUL_PI_RULE_ID)

    task = create_task(conn, workspace["id"], session_id, task_summary)
    decision = create_routing_decision(
        conn,
        workspace["id"],
        session_id,
        task["id"],
        selection["selected_mode"],
        selection["selected_runtime"],
        selection["reason_code"],
        selection["confidence"],
        matched_rule_ids=matched_rule_ids,
        considered_paths=selection["considered_paths"],
        requires_ack=selection["requires_ack"],
    )
    run = create_runtime_run(
        conn,
        workspace["id"],
        session_id,
        task["id"],
        decision["id"],
        selection["selected_mode"],
        selection["selected_runtime"],
    )
    assert get_runtime_run(conn, run["id"]) is not None
    return {
        "task_id": task["id"],
        "decision_id": decision["id"],
        "run_id": run["id"],
        "selected_mode": selection["selected_mode"],
        "selected_runtime": selection["selected_runtime"],
        "reason_code": selection["reason_code"],
        "confidence": selection["confidence"],
        "matched_rule_ids": matched_rule_ids,
    }
