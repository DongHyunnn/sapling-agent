from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import TypedDict

from ...storage import apply_migrations, default_db_path, open_db
from ...storage.repositories import complete_runtime_run, get_runtime_run


class PiRuntimeResult(TypedDict):
    run_id: str
    status: str
    outcome_summary: str
    host_brokered_execution: bool


def normalize_pi_result(run_id: str, status: str, outcome_summary: str) -> PiRuntimeResult:
    return {
        "run_id": run_id,
        "status": status,
        "outcome_summary": outcome_summary,
        "host_brokered_execution": True,
    }


def run_pi_task(workspace_path: Path, run_id: str) -> PiRuntimeResult:
    capabilities_module = import_module("sapling.bridges.gateway_bridge.capabilities")
    capabilities = capabilities_module.load_bridge_capabilities()
    capabilities_module.validate_bridge_capabilities(capabilities)
    pi_capability = capabilities["pi"]
    if not pi_capability["enabled"]:
        raise ValueError("bridge_capability_mismatch")

    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    run = get_runtime_run(conn, run_id)
    if run is None:
        raise ValueError("run_not_found")
    if run["selected_runtime"] != "pi" or run["selected_mode"] not in {"seed", "sapling"}:
        raise ValueError("bridge_capability_mismatch")

    outcome_summary = f"host-brokered pi execution via {pi_capability['bridge_id']}"
    completed = complete_runtime_run(conn, run_id, "succeeded", outcome_summary=outcome_summary)
    return normalize_pi_result(completed["id"], completed["status"], completed["outcome_summary"] or outcome_summary)
