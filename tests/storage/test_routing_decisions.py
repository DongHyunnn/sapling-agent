from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.db import open_db
from sapling.storage.migrate import apply_migrations
from sapling.storage.repositories.routing_decisions import create_routing_decision, get_routing_decision
from sapling.storage.repositories.sessions import create_session
from sapling.storage.repositories.tasks import create_task
from sapling.storage.repositories.workspaces import resolve_workspace


class RoutingDecisionTests(unittest.TestCase):
    def test_create_and_get_routing_decision(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            session = create_session(conn, workspace["id"])
            task = create_task(conn, workspace["id"], session["id"], "route task")

            created = create_routing_decision(
                conn,
                workspace["id"],
                session["id"],
                task["id"],
                "sapling",
                "pi",
                "simple_task_low_risk",
                0.81,
                matched_rule_ids=["rule_1"],
                considered_paths=["seed", "sapling"],
                requires_ack=True,
                outcome="pending",
            )
            loaded = get_routing_decision(conn, created["id"])

            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded["matched_rule_ids"], ["rule_1"])
            self.assertEqual(loaded["considered_paths"], ["seed", "sapling"])
            self.assertTrue(loaded["requires_ack"])
            self.assertEqual(loaded["outcome"], "pending")


if __name__ == "__main__":
    unittest.main()
