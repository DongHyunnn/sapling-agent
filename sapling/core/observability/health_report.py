from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Any

from ...config.loader import load_settings
from ...storage import apply_migrations, default_db_path, open_db
from ...storage.db import SQLITE_BUSY_TIMEOUT_MS


def _sqlite_hardening_report(workspace_path: Path) -> dict[str, Any]:
    db_path = default_db_path(workspace_path)
    if not db_path.exists():
        return {
            "journal_mode": None,
            "foreign_keys": False,
            "busy_timeout_ms": 0,
            "integrity_check": "unavailable",
            "foreign_key_violations": 0,
            "wal_enabled": False,
            "busy_timeout_configured": False,
            "ok": False,
        }

    conn = open_db(db_path)
    journal_mode_row = conn.execute("PRAGMA journal_mode").fetchone()
    busy_timeout_row = conn.execute("PRAGMA busy_timeout").fetchone()
    foreign_keys_row = conn.execute("PRAGMA foreign_keys").fetchone()
    integrity_check_row = conn.execute("PRAGMA quick_check").fetchone()
    foreign_key_violations = conn.execute("PRAGMA foreign_key_check").fetchall()

    journal_mode = str(journal_mode_row[0]).lower() if journal_mode_row is not None else None
    busy_timeout_ms = int(busy_timeout_row[0]) if busy_timeout_row is not None else 0
    foreign_keys = bool(int(foreign_keys_row[0])) if foreign_keys_row is not None else False
    integrity_check = str(integrity_check_row[0]).lower() if integrity_check_row is not None else "unavailable"
    wal_enabled = journal_mode == "wal"
    busy_timeout_configured = busy_timeout_ms >= SQLITE_BUSY_TIMEOUT_MS

    return {
        "journal_mode": journal_mode,
        "foreign_keys": foreign_keys,
        "busy_timeout_ms": busy_timeout_ms,
        "integrity_check": integrity_check,
        "foreign_key_violations": len(foreign_key_violations),
        "wal_enabled": wal_enabled,
        "busy_timeout_configured": busy_timeout_configured,
        "ok": bool(wal_enabled and foreign_keys and busy_timeout_configured and integrity_check == "ok" and not foreign_key_violations),
    }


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

    sqlite_hardening = _sqlite_hardening_report(workspace_path)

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
        "sqlite_hardening": sqlite_hardening,
        "artifact_path_status": artifact_path_status,
        "audit_log_status": audit_log_status,
        "supported_replay_fixture_types": sorted(allowed_fixture_types),
        "ok": bool(
            db_path.exists()
            and settings
            and migration_count > 0
            and bridge_status == "ok"
            and sqlite_hardening["ok"]
        ),
    }
