from __future__ import annotations

from typing import Any, TypedDict


ALLOWED_FIXTURE_TYPES = {
    "resume",
    "routing",
    "fallback_readback",
    "candidate_lifecycle_readback",
    "runtime_handoff",
    "bridge_capability",
    "extension_safety",
    "alias_resolution",
}


class ReplayResult(TypedDict):
    fixture_id: str
    fixture_type: str | None
    ok: bool
    passed: bool
    mismatch_count: int
    mismatches: list[str]


def replay_result(*, fixture_id: str, fixture_type: str | None, mismatches: list[str]) -> ReplayResult:
    passed = len(mismatches) == 0
    return {
        "fixture_id": fixture_id,
        "fixture_type": fixture_type,
        "ok": passed,
        "passed": passed,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }


def assert_contract_fixture(fixture: dict[str, Any]) -> ReplayResult:
    required = {"fixture_id", "fixture_type", "input_refs", "frozen_ids", "frozen_timestamps", "expected_outputs"}
    missing = sorted(required.difference(fixture))
    mismatches = list(missing)
    fixture_type = fixture.get("fixture_type")
    if fixture_type is not None and fixture_type not in ALLOWED_FIXTURE_TYPES:
        mismatches.append("fixture_type")
    if "input_refs" in fixture and not isinstance(fixture["input_refs"], dict):
        mismatches.append("input_refs")
    if "frozen_ids" in fixture and not isinstance(fixture["frozen_ids"], dict):
        mismatches.append("frozen_ids")
    if "frozen_timestamps" in fixture and not isinstance(fixture["frozen_timestamps"], dict):
        mismatches.append("frozen_timestamps")
    if "expected_outputs" in fixture and not isinstance(fixture["expected_outputs"], dict):
        mismatches.append("expected_outputs")
    if "expected_errors" in fixture and not isinstance(fixture["expected_errors"], dict):
        mismatches.append("expected_errors")
    if "artifact_refs" in fixture:
        artifact_refs = fixture["artifact_refs"]
        if not isinstance(artifact_refs, list) or any(not isinstance(item, str) for item in artifact_refs):
            mismatches.append("artifact_refs")
    if fixture_type in {"bridge_capability", "extension_safety"}:
        capabilities = fixture.get("input_refs", {}).get("capabilities") if isinstance(fixture.get("input_refs"), dict) else None
        if not isinstance(capabilities, dict):
            mismatches.append("input_refs.capabilities")
    if fixture_type == "alias_resolution":
        input_refs = fixture.get("input_refs") if isinstance(fixture.get("input_refs"), dict) else None
        if input_refs and bool(input_refs.get("create_if_missing")):
            frozen_ids = fixture.get("frozen_ids") if isinstance(fixture.get("frozen_ids"), dict) else None
            if not frozen_ids or not isinstance(frozen_ids.get("workspace_id"), str):
                mismatches.append("frozen_ids.workspace_id")
    return replay_result(
        fixture_id=str(fixture.get("fixture_id", "unknown")),
        fixture_type=fixture_type if isinstance(fixture_type, str) else None,
        mismatches=mismatches,
    )
