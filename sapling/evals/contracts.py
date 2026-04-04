from __future__ import annotations

from typing import Any


ALLOWED_FIXTURE_TYPES = {"resume", "routing", "fallback", "candidate_lifecycle", "runtime_handoff", "bridge_capability", "extension_safety"}


def assert_contract_fixture(fixture: dict[str, Any]) -> dict[str, Any]:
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
    return {
        "fixture_id": fixture.get("fixture_id", "unknown"),
        "passed": len(mismatches) == 0,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }
