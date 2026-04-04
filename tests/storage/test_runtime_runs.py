from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.db import open_db
from sapling.storage.migrate import apply_migrations
from sapling.storage.repositories.routing_decisions import create_routing_decision
from sapling.storage.repositories.runtime_runs import (
    complete_runtime_run,
    create_runtime_run,
    get_runtime_run,
    resolve_decision_id_for_run,
)
from sapling.storage.repositories.sessions import create_session
from sapling.storage.repositories.tasks import create_task
from sapling.storage.repositories.workspaces import resolve_workspace


class RuntimeRunTests(unittest.TestCase):
    def test_runtime_run_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            session = create_session(conn, workspace["id"])
            task = create_task(conn, workspace["id"], session["id"], "run task")
            decision = create_routing_decision(
                conn,
                workspace["id"],
                session["id"],
                task["id"],
                "seed",
                "pi",
                "simple_task_low_risk",
                0.9,
            )

            created = create_runtime_run(conn, workspace["id"], session["id"], task["id"], decision["id"], "seed", "pi")
            self.assertEqual(resolve_decision_id_for_run(conn, created["id"]), decision["id"])

            completed = complete_runtime_run(conn, created["id"], "succeeded", outcome_summary="ok")
            loaded = get_runtime_run(conn, created["id"])

            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(completed["status"], "succeeded")
            self.assertEqual(loaded["outcome_summary"], "ok")

    def test_runtime_run_rejects_unknown_decision(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            session = create_session(conn, workspace["id"])
            task = create_task(conn, workspace["id"], session["id"], "run task")

            with self.assertRaisesRegex(ValueError, "decision_not_found"):
                create_runtime_run(conn, workspace["id"], session["id"], task["id"], "route_missing", "seed", "pi")

    def test_runtime_run_rejects_decision_mode_runtime_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            session = create_session(conn, workspace["id"])
            task = create_task(conn, workspace["id"], session["id"], "run task")
            decision = create_routing_decision(
                conn,
                workspace["id"],
                session["id"],
                task["id"],
                "seed",
                "pi",
                "simple_task_low_risk",
                0.9,
            )

            with self.assertRaisesRegex(ValueError, "decision_runtime_mismatch"):
                create_runtime_run(conn, workspace["id"], session["id"], task["id"], decision["id"], "sapling", "host")


if __name__ == "__main__":
    unittest.main()
