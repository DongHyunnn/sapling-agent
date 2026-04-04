from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Any

from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import resolve_workspace
from .contracts import assert_contract_fixture


def _enforce_frozen(fixture: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    mismatches: list[str] = []
    for key, expected in fixture["frozen_ids"].items():
        actual_value = actual.get(key, fixture["input_refs"].get(key))
        if actual_value != expected:
            mismatches.append(f"frozen_id:{key}")
    for key, expected in fixture["frozen_timestamps"].items():
        actual_value = actual.get(key, fixture["input_refs"].get(key))
        if actual_value != expected:
            mismatches.append(f"frozen_timestamp:{key}")
    return mismatches


def _result_for_mismatches(fixture_id: str, mismatches: list[str]) -> dict[str, Any]:
    return {
        "fixture_id": fixture_id,
        "passed": len(mismatches) == 0,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }


def replay_fixture(fixture: dict[str, Any], workspace_path: Path) -> dict[str, Any]:
    contract_result = assert_contract_fixture(fixture)
    if not contract_result["passed"]:
        return contract_result

    frozen_ids = fixture["frozen_ids"]
    frozen_timestamps = fixture["frozen_timestamps"]
    if not isinstance(frozen_ids, dict) or not isinstance(frozen_timestamps, dict):
        return {
            "fixture_id": fixture["fixture_id"],
            "passed": False,
            "mismatch_count": 1,
            "mismatches": ["frozen_shape"],
        }

    fixture_type = fixture["fixture_type"]
    if fixture_type == "resume":
        session_module = import_module("sapling.core.sessions.lifecycle")
        try:
            resumed = session_module.resume_session(workspace_path, fixture["input_refs"].get("session_id"))
        except ValueError as exc:
            resumed = None
            if fixture.get("expected_errors", {}).get("code") == str(exc):
                return _result_for_mismatches(fixture["fixture_id"], _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture["fixture_id"], ["unexpected_error"])
        if resumed is None and "expected_errors" in fixture:
            if fixture["expected_errors"].get("code") == "resume_not_available":
                return _result_for_mismatches(fixture["fixture_id"], _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture["fixture_id"], ["unexpected_error"])
        expected = fixture["expected_outputs"]
        mismatches = _enforce_frozen(fixture, resumed or {})
        for key, value in expected.items():
            if resumed is None or resumed.get(key) != value:
                mismatches.append(key)
        return _result_for_mismatches(fixture["fixture_id"], mismatches)

    if fixture_type == "routing":
        explain_module = import_module("sapling.core.policy.explain")
        try:
            explained = explain_module.explain_decision(
                workspace_path,
                decision_id=fixture["input_refs"].get("decision_id"),
                run_id=fixture["input_refs"].get("run_id"),
            )
        except ValueError as exc:
            if fixture.get("expected_errors", {}).get("code") == str(exc):
                return _result_for_mismatches(fixture["fixture_id"], _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture["fixture_id"], ["unexpected_error"])
        expected = fixture["expected_outputs"]
        mismatches = _enforce_frozen(fixture, explained)
        for key, value in expected.items():
            if explained.get(key) != value:
                mismatches.append(key)
        return _result_for_mismatches(fixture["fixture_id"], mismatches)

    if fixture_type == "fallback":
        fallback_module = import_module("sapling.core.fallback.service")
        conn = open_db(default_db_path(workspace_path))
        apply_migrations(conn)
        workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
        items = fallback_module.list_fallback_events(conn, workspace["id"], fixture["input_refs"].get("status"))
        mismatches = _enforce_frozen(fixture, fixture["input_refs"])
        expected_outputs = fixture["expected_outputs"]
        if "count" in expected_outputs and len(items) != expected_outputs["count"]:
            mismatches.append("count")
        if "statuses" in expected_outputs:
            actual_statuses = [item["status"] for item in items]
            if actual_statuses != expected_outputs["statuses"]:
                mismatches.append("statuses")
        return _result_for_mismatches(fixture["fixture_id"], mismatches)

    if fixture_type == "candidate_lifecycle":
        candidate_module = import_module("sapling.core.learning.candidates")
        conn = open_db(default_db_path(workspace_path))
        apply_migrations(conn)
        workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
        items = candidate_module.list_candidates(conn, workspace["id"], fixture["input_refs"].get("status"))
        mismatches = _enforce_frozen(fixture, fixture["input_refs"])
        expected_outputs = fixture["expected_outputs"]
        if "count" in expected_outputs and len(items) != expected_outputs["count"]:
            mismatches.append("count")
        if "statuses" in expected_outputs:
            actual_statuses = [item["status"] for item in items]
            if actual_statuses != expected_outputs["statuses"]:
                mismatches.append("statuses")
        if "revisions" in expected_outputs:
            actual_revisions = [item["revision"] for item in items]
            if actual_revisions != expected_outputs["revisions"]:
                mismatches.append("revisions")
        return _result_for_mismatches(fixture["fixture_id"], mismatches)

    if fixture_type == "runtime_handoff":
        handoff_module = import_module("sapling.core.orchestration.grove_handoff")
        handoff = handoff_module.build_runtime_handoff(workspace_path, fixture["input_refs"]["decision_id"])
        handoff_module.validate_runtime_handoff(handoff)
        expected = fixture["expected_outputs"]
        mismatches = _enforce_frozen(fixture, handoff)
        for key, value in expected.items():
            if handoff.get(key) != value:
                mismatches.append(key)
        return _result_for_mismatches(fixture["fixture_id"], mismatches)

    if fixture_type == "bridge_capability":
        capability_module = import_module("sapling.bridges.gateway_bridge.capabilities")
        capabilities = fixture["input_refs"].get("capabilities") or capability_module.load_bridge_capabilities()
        try:
            capability_module.validate_bridge_capabilities(capabilities)
        except ValueError as exc:
            expected_error = fixture.get("expected_errors", {}).get("code")
            if expected_error == str(exc):
                return _result_for_mismatches(fixture["fixture_id"], _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture["fixture_id"], ["unexpected_error"])
        expected_outputs = fixture["expected_outputs"]
        mismatches = _enforce_frozen(fixture, fixture["input_refs"])
        if "enabled" in expected_outputs:
            actual_enabled = {key: value["enabled"] for key, value in capabilities.items()}
            if actual_enabled != expected_outputs["enabled"]:
                mismatches.append("enabled")
        return _result_for_mismatches(fixture["fixture_id"], mismatches)

    if fixture_type == "extension_safety":
        capability_module = import_module("sapling.bridges.gateway_bridge.capabilities")
        capabilities = fixture["input_refs"]["capabilities"]
        try:
            capability_module.validate_bridge_capabilities(capabilities)
        except ValueError as exc:
            expected_error = fixture.get("expected_errors", {}).get("code")
            if expected_error == str(exc):
                return _result_for_mismatches(fixture["fixture_id"], _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture["fixture_id"], ["unexpected_error"])
        return _result_for_mismatches(fixture["fixture_id"], ["unexpected_success"])

    return {
        "fixture_id": fixture["fixture_id"],
        "passed": False,
        "mismatch_count": 1,
        "mismatches": ["unsupported_fixture_type"],
    }
