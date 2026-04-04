from __future__ import annotations

import unittest

from sapling.evals.contracts import assert_contract_fixture


class EvalContractTests(unittest.TestCase):
    def test_assert_contract_fixture_detects_missing_fields(self) -> None:
        result = assert_contract_fixture({"fixture_id": "fx_1"})
        self.assertFalse(result["passed"])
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
        self.assertIn("frozen_ids", result["mismatches"])
        self.assertIn("frozen_timestamps", result["mismatches"])


if __name__ == "__main__":
    unittest.main()
