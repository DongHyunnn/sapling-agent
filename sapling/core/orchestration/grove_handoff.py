from __future__ import annotations

from pathlib import Path
from typing import Any

from sapling.config.loader import load_settings
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import get_routing_decision, get_runtime_run, resolve_workspace


def build_runtime_handoff(workspace_path: Path, decision_id: str) -> dict[str, Any]:
    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
    decision = get_routing_decision(conn, decision_id)
    if decision is None or decision["workspace_id"] != workspace["id"]:
        raise ValueError("decision_not_found")
    task = conn.execute("SELECT id, title FROM tasks WHERE id = ?", (decision["task_id"],)).fetchone()
    if task is None:
        raise ValueError("task_not_found")
    run = conn.execute("SELECT id FROM runtime_runs WHERE decision_id = ? ORDER BY created_at DESC, id DESC LIMIT 1", (decision_id,)).fetchone()
    latest_snapshot = conn.execute(
        "SELECT id FROM resume_snapshots WHERE workspace_id = ? AND session_id = ? ORDER BY snapshot_timestamp DESC, id DESC LIMIT 1",
        (workspace["id"], decision["session_id"]),
    ).fetchone()
    conventions = conn.execute(
        "SELECT statement FROM workspace_conventions WHERE workspace_id = ? ORDER BY confidence DESC, key ASC LIMIT 2",
        (workspace["id"],),
    ).fetchall()
    verifier_defaults = load_settings().get("verifiers", {}).get("verifiers", {}).get("default", ["python -m unittest"])
    return {
        "decision_id": decision["id"],
        "task_id": task["id"],
        "selected_mode": decision["selected_mode"],
        "selected_runtime": decision["selected_runtime"],
        "session_summary": task["title"],
        "active_task_spec": task["title"],
        "relevant_files": [],
        "workspace_rules": [row["statement"] for row in conventions],
        "known_pitfalls": ["Do not silently fallback"],
        "desired_outcome": "Produce a safe reconciled result.",
        "verification_requirements": [str(item) for item in verifier_defaults],
        "source_snapshot_id": latest_snapshot["id"] if latest_snapshot is not None else None,
        "source_run_id": run["id"] if run is not None else None,
    }


def validate_runtime_handoff(handoff: dict[str, Any]) -> None:
    required = [
        "decision_id",
        "task_id",
        "selected_mode",
        "selected_runtime",
        "session_summary",
        "active_task_spec",
        "relevant_files",
        "workspace_rules",
        "known_pitfalls",
        "desired_outcome",
        "verification_requirements",
    ]
    missing = [field for field in required if field not in handoff]
    if missing:
        raise ValueError("invalid_runtime_handoff")
    if handoff["selected_mode"] not in {"seed", "sapling", "grove"}:
        raise ValueError("invalid_runtime_handoff")
    if handoff["selected_runtime"] not in {"pi", "omo", "host"}:
        raise ValueError("invalid_runtime_handoff")
    if not isinstance(handoff["verification_requirements"], list) or len(handoff["verification_requirements"]) == 0:
        raise ValueError("invalid_runtime_handoff")
    if not isinstance(handoff["decision_id"], str) or not handoff["decision_id"]:
        raise ValueError("invalid_runtime_handoff")
