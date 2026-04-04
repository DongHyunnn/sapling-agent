from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.policy.explain import explain_decision
from sapling.core.policy.router import route_task
from sapling.core.sessions.lifecycle import start_session


class ExplainTests(unittest.TestCase):
    def test_explain_by_decision_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")

            explained = explain_decision(workspace, decision_id=routed["decision_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["reason_code"], routed["reason_code"])

    def test_explain_by_run_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])

    def test_explain_requires_one_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            with self.assertRaisesRegex(ValueError, "explain_target_required"):
                explain_decision(workspace)

    def test_explain_rejects_both_targets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            with self.assertRaisesRegex(ValueError, "explain_target_conflict"):
                explain_decision(workspace, decision_id="route_1", run_id="run_1")


if __name__ == "__main__":
    unittest.main()
