from __future__ import annotations

import unittest

from sapling.core.policy.scoring import classify_request, score_request


class ScoringTests(unittest.TestCase):
    def test_classify_request_marks_complex_change(self) -> None:
        classified = classify_request("architecture refactor for multi-file handoff")
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_score_request_prefers_history_for_default_path(self) -> None:
        classified = classify_request("fix typo")
        scored = score_request(classified, has_history=True)
        self.assertLess(scored["complexity_score"], 0.5)
        self.assertLess(scored["risk_score"], 0.5)


if __name__ == "__main__":
    unittest.main()
