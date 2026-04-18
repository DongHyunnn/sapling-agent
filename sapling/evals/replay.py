from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Any

from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import resolve_workspace
from .contracts import ReplayResult, assert_contract_fixture, replay_result


def _enforce_frozen(fixture: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    mismatches: list[str] = []
    for key, expected in fixture["frozen_ids"].items():
        if actual.get(key) != expected:
            mismatches.append(f"frozen_id:{key}")
    for key, expected in fixture["frozen_timestamps"].items():
        if actual.get(key) != expected:
            mismatches.append(f"frozen_timestamp:{key}")
    return mismatches


def _result_for_mismatches(fixture: dict[str, Any], mismatches: list[str]) -> ReplayResult:
    return replay_result(
        fixture_id=str(fixture["fixture_id"]),
        fixture_type=str(fixture.get("fixture_type")) if fixture.get("fixture_type") is not None else None,
        mismatches=mismatches,
    )


def _readback_actual(input_refs: dict[str, Any], items: list[dict[str, Any]]) -> dict[str, Any]:
    actual = dict(input_refs)
    if items:
        actual.update(items[0])
    return actual


def _resume_expected_error_actual(expected_error: str | None, input_refs: dict[str, Any]) -> dict[str, Any]:
    if expected_error == "resume_not_available":
        return {}
    return input_refs


def replay_fixture(fixture: dict[str, Any], workspace_path: Path) -> ReplayResult:
    contract_result = assert_contract_fixture(fixture)
    if not contract_result["passed"]:
        return contract_result

    frozen_ids = fixture["frozen_ids"]
    frozen_timestamps = fixture["frozen_timestamps"]
    if not isinstance(frozen_ids, dict) or not isinstance(frozen_timestamps, dict):
        return _result_for_mismatches(fixture, ["frozen_shape"])

    fixture_type = fixture["fixture_type"]
    if fixture_type == "resume":
        session_module = import_module("sapling.core.sessions.lifecycle")
        expected_error = fixture.get("expected_errors", {}).get("code")
        try:
            resumed = session_module.resume_session(workspace_path, fixture["input_refs"].get("session_id"))
        except ValueError as exc:
            resumed = None
            if expected_error == str(exc):
                actual = _resume_expected_error_actual(expected_error, fixture["input_refs"])
                return _result_for_mismatches(fixture, _enforce_frozen(fixture, actual))
            return _result_for_mismatches(fixture, ["unexpected_error"])
        if resumed is None and "expected_errors" in fixture:
            if expected_error == "resume_not_available":
                actual = _resume_expected_error_actual(expected_error, fixture["input_refs"])
                return _result_for_mismatches(fixture, _enforce_frozen(fixture, actual))
            return _result_for_mismatches(fixture, ["unexpected_error"])
        expected = fixture["expected_outputs"]
        mismatches = _enforce_frozen(fixture, resumed or {})
        for key, value in expected.items():
            if resumed is None or resumed.get(key) != value:
                mismatches.append(key)
        return _result_for_mismatches(fixture, mismatches)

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
                return _result_for_mismatches(fixture, _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture, ["unexpected_error"])
        expected = fixture["expected_outputs"]
        mismatches = _enforce_frozen(fixture, explained)
        for key, value in expected.items():
            if explained.get(key) != value:
                mismatches.append(key)
        return _result_for_mismatches(fixture, mismatches)

    if fixture_type == "fallback_readback":
        fallback_module = import_module("sapling.core.fallback.service")
        conn = open_db(default_db_path(workspace_path))
        apply_migrations(conn)
        workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
        items = fallback_module.list_fallback_events(conn, workspace["id"], fixture["input_refs"].get("status"))
        mismatches = _enforce_frozen(fixture, _readback_actual(fixture["input_refs"], items))
        expected_outputs = fixture["expected_outputs"]
        if "count" in expected_outputs and len(items) != expected_outputs["count"]:
            mismatches.append("count")
        if "statuses" in expected_outputs:
            actual_statuses = [item["status"] for item in items]
            if actual_statuses != expected_outputs["statuses"]:
                mismatches.append("statuses")
        return _result_for_mismatches(fixture, mismatches)

    if fixture_type == "candidate_lifecycle_readback":
        candidate_module = import_module("sapling.core.learning.candidates")
        conn = open_db(default_db_path(workspace_path))
        apply_migrations(conn)
        workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
        items = candidate_module.list_candidates(conn, workspace["id"], fixture["input_refs"].get("status"))
        mismatches = _enforce_frozen(fixture, _readback_actual(fixture["input_refs"], items))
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
        return _result_for_mismatches(fixture, mismatches)

    if fixture_type == "alias_resolution":
        workspace_module = import_module("sapling.storage.repositories.workspaces")
        conn = open_db(default_db_path(workspace_path))
        apply_migrations(conn)
        try:
            resolved = workspace_module.resolve_workspace_alias(
                conn,
                workspace_path,
                expected_workspace_id=fixture["input_refs"].get("workspace_id"),
                create_if_missing=bool(fixture["input_refs"].get("create_if_missing", False)),
            )
        except ValueError as exc:
            expected_error = fixture.get("expected_errors", {}).get("code")
            if expected_error == str(exc):
                return _result_for_mismatches(fixture, _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture, ["unexpected_error"])
        expected_outputs = fixture["expected_outputs"]
        actual = {"workspace_id": resolved["id"], "path_alias": resolved["path_alias"]}
        mismatches = _enforce_frozen(fixture, actual)
        for key, value in expected_outputs.items():
            if actual.get(key) != value:
                mismatches.append(key)
        return _result_for_mismatches(fixture, mismatches)

    if fixture_type == "runtime_handoff":
        handoff_module = import_module("sapling.core.orchestration.grove_handoff")
        try:
            handoff = handoff_module.build_runtime_handoff(workspace_path, fixture["input_refs"]["decision_id"])
            handoff_module.validate_runtime_handoff(handoff)
        except ValueError as exc:
            expected_error = fixture.get("expected_errors", {}).get("code")
            if expected_error == str(exc):
                return _result_for_mismatches(fixture, _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture, ["unexpected_error"])
        expected = fixture["expected_outputs"]
        mismatches = _enforce_frozen(fixture, handoff)
        for key, value in expected.items():
            if handoff.get(key) != value:
                mismatches.append(key)
        return _result_for_mismatches(fixture, mismatches)

    if fixture_type == "bridge_capability":
        capability_module = import_module("sapling.bridges.gateway_bridge.capabilities")
        capabilities = fixture["input_refs"].get("capabilities")
        if not isinstance(capabilities, dict):
            return _result_for_mismatches(fixture, ["input_refs.capabilities"])
        try:
            capability_module.validate_bridge_capabilities(capabilities)
        except ValueError as exc:
            expected_error = fixture.get("expected_errors", {}).get("code")
            if expected_error == str(exc):
                return _result_for_mismatches(fixture, _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture, ["unexpected_error"])
        expected_outputs = fixture["expected_outputs"]
        mismatches = _enforce_frozen(fixture, fixture["input_refs"])
        if "enabled" in expected_outputs:
            actual_enabled = {key: value["enabled"] for key, value in capabilities.items()}
            if actual_enabled != expected_outputs["enabled"]:
                mismatches.append("enabled")
        return _result_for_mismatches(fixture, mismatches)

    if fixture_type == "extension_safety":
        capability_module = import_module("sapling.bridges.gateway_bridge.capabilities")
        capabilities = fixture["input_refs"].get("capabilities")
        if not isinstance(capabilities, dict):
            return _result_for_mismatches(fixture, ["input_refs.capabilities"])
        try:
            capability_module.validate_bridge_capabilities(capabilities)
        except ValueError as exc:
            expected_error = fixture.get("expected_errors", {}).get("code")
            if expected_error == str(exc):
                return _result_for_mismatches(fixture, _enforce_frozen(fixture, fixture["input_refs"]))
            return _result_for_mismatches(fixture, ["unexpected_error"])
        return _result_for_mismatches(fixture, ["unexpected_success"])

    return _result_for_mismatches(fixture, ["unsupported_fixture_type"])
