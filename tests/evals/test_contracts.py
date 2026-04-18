from __future__ import annotations

import unittest

from sapling.evals.contracts import assert_contract_fixture


class EvalContractTests(unittest.TestCase):
    def test_assert_contract_fixture_detects_missing_fields(self) -> None:
        result = assert_contract_fixture({"fixture_id": "fx_1"})
        self.assertFalse(result["passed"])
        self.assertFalse(result["ok"])
        self.assertIsNone(result["fixture_type"])
        self.assertGreater(result["mismatch_count"], 0)

    def test_assert_contract_fixture_rejects_invalid_fixture_type(self) -> None:
        result = assert_contract_fixture(
            {
                "fixture_id": "fx_bad",
                "fixture_type": "bad_type",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
            }
        )
        self.assertFalse(result["passed"])
        self.assertFalse(result["ok"])
        self.assertEqual(result["fixture_type"], "bad_type")
        self.assertIn("fixture_type", result["mismatches"])

    def test_assert_contract_fixture_rejects_invalid_frozen_shapes(self) -> None:
        result = assert_contract_fixture(
            {
                "fixture_id": "fx_bad_shapes",
                "fixture_type": "resume",
                "input_refs": {},
                "frozen_ids": [],
                "frozen_timestamps": [],
                "expected_outputs": {},
            }
        )
        self.assertFalse(result["passed"])
        self.assertFalse(result["ok"])
        self.assertEqual(result["fixture_type"], "resume")
        self.assertIn("frozen_ids", result["mismatches"])
        self.assertIn("frozen_timestamps", result["mismatches"])

    def test_assert_contract_fixture_rejects_legacy_replay_names_for_readback_only_fixtures(self) -> None:
        for fixture_type in ("fallback", "candidate_lifecycle"):
            with self.subTest(fixture_type=fixture_type):
                result = assert_contract_fixture(
                    {
                        "fixture_id": f"fx_{fixture_type}",
                        "fixture_type": fixture_type,
                        "input_refs": {},
                        "frozen_ids": {},
                        "frozen_timestamps": {},
                        "expected_outputs": {},
                    }
                )
                self.assertFalse(result["passed"])
                self.assertIn("fixture_type", result["mismatches"])

    def test_assert_contract_fixture_accepts_explicit_readback_fixture_types(self) -> None:
        for fixture_type in ("fallback_readback", "candidate_lifecycle_readback"):
            with self.subTest(fixture_type=fixture_type):
                result = assert_contract_fixture(
                    {
                        "fixture_id": f"fx_{fixture_type}",
                        "fixture_type": fixture_type,
                        "input_refs": {},
                        "frozen_ids": {},
                        "frozen_timestamps": {},
                        "expected_outputs": {},
                    }
                )
                self.assertTrue(result["passed"])
                self.assertEqual(result["mismatches"], [])

    def test_assert_contract_fixture_rejects_submit_flow_replay_scope(self) -> None:
        result = assert_contract_fixture(
            {
                "fixture_id": "fx_submit_flow",
                "fixture_type": "submit_flow",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
            }
        )
        self.assertFalse(result["passed"])
        self.assertIn("fixture_type", result["mismatches"])

    def test_assert_contract_fixture_rejects_sidecar_submit_transport_scope(self) -> None:
        result = assert_contract_fixture(
            {
                "fixture_id": "fx_sidecar_submit",
                "fixture_type": "sidecar_submit",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
            }
        )
        self.assertFalse(result["passed"])
        self.assertIn("fixture_type", result["mismatches"])

    def test_assert_contract_fixture_rejects_invalid_artifact_refs(self) -> None:
        result = assert_contract_fixture(
            {
                "fixture_id": "fx_bad_artifacts",
                "fixture_type": "resume",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
                "artifact_refs": "artifact-1",
            }
        )
        self.assertFalse(result["passed"])
        self.assertIn("artifact_refs", result["mismatches"])

    def test_assert_contract_fixture_accepts_string_artifact_refs(self) -> None:
        result = assert_contract_fixture(
            {
                "fixture_id": "fx_artifacts",
                "fixture_type": "resume",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
                "artifact_refs": ["artifact-1", "artifact-2"],
            }
        )
        self.assertTrue(result["passed"])
        self.assertEqual(result["mismatches"], [])

    def test_assert_contract_fixture_requires_preserved_capabilities_for_bridge_replay(self) -> None:
        result = assert_contract_fixture(
            {
                "fixture_id": "fx_bridge_missing_capabilities",
                "fixture_type": "bridge_capability",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"enabled": {"pi": True, "omo": False}},
            }
        )
        self.assertFalse(result["passed"])
        self.assertIn("input_refs.capabilities", result["mismatches"])

    def test_assert_contract_fixture_requires_frozen_workspace_id_for_alias_creation(self) -> None:
        result = assert_contract_fixture(
            {
                "fixture_id": "fx_alias_create",
                "fixture_type": "alias_resolution",
                "input_refs": {"create_if_missing": True},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
            }
        )
        self.assertFalse(result["passed"])
        self.assertIn("frozen_ids.workspace_id", result["mismatches"])


if __name__ == "__main__":
    unittest.main()
