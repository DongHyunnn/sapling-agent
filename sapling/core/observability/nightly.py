from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Any

from ...storage import apply_migrations, default_db_path, open_db
from ...storage.repositories import resolve_workspace


def sample_nightly_maintenance_flow(workspace_path: Path) -> dict[str, Any]:
    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
    decayed = import_module("sapling.core.learning.prune").apply_decay(conn, workspace["id"])
    report = import_module("sapling.core.observability.health_report").build_health_report(workspace_path)
    return {
        "workspace_id": workspace["id"],
        "decayed_candidates": decayed,
        "health_report": report,
        "completed": True,
    }
