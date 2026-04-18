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
    resolve_run_id_for_decision,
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

    def test_runtime_run_persists_typed_changed_files(self) -> None:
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
            completed = complete_runtime_run(
                conn,
                created["id"],
                "succeeded",
                outcome_summary="ok",
                changed_files=["docs/my notes.txt"],
            )
            loaded = get_runtime_run(conn, created["id"])

            self.assertEqual(completed["changed_files"], ["docs/my notes.txt"])
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded["changed_files"], ["docs/my notes.txt"])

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

    def test_runtime_run_rejects_invalid_status_writes(self) -> None:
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

            with self.assertRaisesRegex(ValueError, "invalid_runtime_run_status"):
                create_runtime_run(
                    conn,
                    workspace["id"],
                    session["id"],
                    task["id"],
                    decision["id"],
                    "seed",
                    "pi",
                    status="paused",
                )

            created = create_runtime_run(conn, workspace["id"], session["id"], task["id"], decision["id"], "seed", "pi")

            with self.assertRaisesRegex(ValueError, "invalid_runtime_run_status"):
                complete_runtime_run(conn, created["id"], "done")

    def test_resolve_run_id_for_decision_returns_latest_run_deterministically(self) -> None:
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

            first_run = create_runtime_run(conn, workspace["id"], session["id"], task["id"], decision["id"], "seed", "pi")
            second_run = create_runtime_run(conn, workspace["id"], session["id"], task["id"], decision["id"], "seed", "pi")

            conn.execute("UPDATE runtime_runs SET created_at = ? WHERE id = ?", ("2026-04-01T00:00:00+00:00", first_run["id"]))
            conn.execute("UPDATE runtime_runs SET created_at = ? WHERE id = ?", ("2026-04-01T00:00:01+00:00", second_run["id"]))
            conn.commit()

            self.assertNotEqual(first_run["id"], second_run["id"])
            self.assertEqual(resolve_run_id_for_decision(conn, decision["id"]), second_run["id"])
            self.assertEqual(resolve_run_id_for_decision(conn, decision["id"]), second_run["id"])


if __name__ == "__main__":
    unittest.main()
