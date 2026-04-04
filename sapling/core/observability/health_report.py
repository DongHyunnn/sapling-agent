from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Any

from ...config.loader import load_settings
from ...storage import apply_migrations, default_db_path, open_db


def build_health_report(workspace_path: Path) -> dict[str, Any]:
    db_path = default_db_path(workspace_path)
    settings = load_settings()
    capabilities_module = import_module("sapling.bridges.gateway_bridge.capabilities")
    capabilities = capabilities_module.load_bridge_capabilities()
    bridge_status = "ok"
    try:
        capabilities_module.validate_bridge_capabilities(capabilities)
    except ValueError:
        bridge_status = "error"

    migration_count = 0
    if db_path.exists():
        conn = open_db(db_path)
        apply_migrations(conn)
        migration_count = conn.execute("SELECT COUNT(*) AS count FROM schema_migrations").fetchone()["count"]

    allowed_fixture_types = import_module("sapling.evals.contracts").ALLOWED_FIXTURE_TYPES
    security_module = import_module("sapling.core.observability.security")
    artifact_path_status = "ok"
    audit_log_status = "error"
    try:
        security_module.validate_artifact_path(workspace_path.resolve(), default_db_path(workspace_path))
    except ValueError:
        artifact_path_status = "error"
    if db_path.exists():
        conn = open_db(db_path)
        apply_migrations(conn)
        events_table = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'events'"
        ).fetchone()
        audit_log_status = "ok" if events_table is not None else "error"

    return {
        "db_status": "ok" if db_path.exists() else "error",
        "config_status": "ok" if settings else "error",
        "bridge_status": bridge_status,
        "migration_status": "ok" if migration_count > 0 else "error",
        "artifact_path_status": artifact_path_status,
        "audit_log_status": audit_log_status,
        "supported_replay_fixture_types": sorted(allowed_fixture_types),
        "ok": bool(db_path.exists() and settings and migration_count > 0 and bridge_status == "ok"),
    }
