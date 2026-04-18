from __future__ import annotations

import unittest

from sapling.core.learning.rule_miner import propose_rule, propose_skill, propose_successful_pi_outcome_learning


class RuleMinerTests(unittest.TestCase):
    def test_propose_rule(self) -> None:
        proposed = propose_rule({"intent": "refactor"}, {"selected_mode": "grove", "selected_runtime": "omo"}, evidence_count=3)
        self.assertEqual(proposed["state"], "probation")
        self.assertEqual(proposed["evidence_count"], 3)

    def test_propose_skill(self) -> None:
        proposed = propose_skill("Fallback approval flow", 2)
        self.assertEqual(proposed["status"], "candidate")

    def test_propose_successful_pi_outcome_learning(self) -> None:
        proposed = propose_successful_pi_outcome_learning(evidence_count=2)
        self.assertEqual(proposed["rule_id"], "learned:successful-pi-execution")
        self.assertEqual(proposed["convention_key"], "successful-pi-execution")
        self.assertEqual(proposed["convention_status"], "candidate")
        self.assertEqual(proposed["candidate"]["status"], "candidate")
        self.assertEqual(proposed["candidate"]["occurrence_count"], 2)


if __name__ == "__main__":
    unittest.main()
