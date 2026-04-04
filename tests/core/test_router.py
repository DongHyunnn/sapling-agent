from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.policy.router import route_task
from sapling.core.sessions.lifecycle import start_session
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import get_routing_decision, get_runtime_run


class RouterTests(unittest.TestCase):
    def test_route_task_creates_task_decision_and_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], "fix typo")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            decision = get_routing_decision(conn, routed["decision_id"])
            run = get_runtime_run(conn, routed["run_id"])

            self.assertTrue(routed["task_id"].startswith("task_"))
            self.assertIsNotNone(decision)
            self.assertIsNotNone(run)
            assert decision is not None and run is not None
            self.assertEqual(run["decision_id"], decision["id"])
            self.assertEqual(decision["task_id"], routed["task_id"])

    def test_route_task_escalates_complex_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], "multi-file architecture refactor")
            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")


if __name__ == "__main__":
    unittest.main()
