from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.policy.router import route_task
from sapling.core.runtime.pi_runtime import normalize_pi_result, run_pi_task
from sapling.core.sessions.lifecycle import start_session


class PiRuntimeTests(unittest.TestCase):
    def test_normalize_pi_result(self) -> None:
        normalized = normalize_pi_result("run_1", "succeeded", "ok")
        self.assertEqual(normalized["run_id"], "run_1")
        self.assertTrue(normalized["host_brokered_execution"])

    def test_run_pi_task_completes_pending_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")

            result = run_pi_task(workspace, routed["run_id"])
            self.assertEqual(result["status"], "succeeded")
            self.assertTrue(result["outcome_summary"].startswith("host-brokered pi execution"))

    def test_run_pi_task_rejects_non_pi_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "multi-file architecture refactor")

            with self.assertRaisesRegex(ValueError, "bridge_capability_mismatch"):
                run_pi_task(workspace, routed["run_id"])


if __name__ == "__main__":
    unittest.main()
