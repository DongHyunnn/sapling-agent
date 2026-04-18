from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.policy.router import route_task
from sapling.core.sessions.lifecycle import start_session, submit_task
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import get_routing_decision, get_runtime_run, upsert_workspace_convention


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
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], "update foo.py and bar.py")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_replace_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'replace "old" with "new" in foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_write_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'write "alpha" to foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_nested_multi_file_write_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'write "alpha" to docs/foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_overwrite_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'overwrite foo.py and bar.py with "alpha"')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_delete_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'delete foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_rename_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'rename foo.py and bar.py to baz.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_move_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'move foo.py and bar.py to baz.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_copy_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'copy foo.py and bar.py to baz.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_insert_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'insert "beta" after "alpha" in foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_insert_before_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'insert "beta" before "alpha" in foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_replace_all_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'replace all "alpha" with "beta" in foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_section_replace_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(
                workspace,
                started["session_id"],
                'replace text between "BEGIN" and "END" with "body" in foo.py and bar.py',
            )
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_prepend_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'prepend "beta" to foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_escalates_explicit_multi_file_replace_all_requests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'replace all "alpha" with "beta" in foo.py and bar.py')
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "pending")
            self.assertIsNone(run["outcome_summary"])

    def test_route_task_keeps_single_file_rename_on_pi(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'rename notes.txt to renamed.txt')

            self.assertEqual(routed["selected_mode"], "sapling")
            self.assertEqual(routed["selected_runtime"], "pi")

    def test_route_task_keeps_quoted_single_target_delete_with_and_in_filename_on_pi(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            (docs_dir / "foo.py and notes.txt").write_text("alpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")

            routed = route_task(workspace, started["session_id"], 'delete "docs/foo.py and notes.txt"')

            self.assertEqual(routed["selected_mode"], "sapling")
            self.assertEqual(routed["selected_runtime"], "pi")

    def test_route_task_surfaces_learned_rule_ids_additively(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            note_path = workspace / "notes.txt"
            note_path.write_text("seed\n", encoding="utf-8")
            _ = submit_task(workspace, started["session_id"], "append 'first learned line' to notes.txt")
            _ = submit_task(workspace, started["session_id"], "append 'second learned line' to notes.txt")

            routed = route_task(workspace, started["session_id"], "append 'third learned line' to notes.txt")
            self.assertEqual(routed["selected_runtime"], "pi")
            self.assertIn("learned:successful-pi-execution", routed["matched_rule_ids"])

    def test_route_task_does_not_surface_inactive_learned_rule_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            _ = upsert_workspace_convention(
                conn,
                started["workspace_id"],
                "successful-pi-execution",
                "Recent lightweight Pi tasks have succeeded consistently in this workspace.",
                "retired",
                0.75,
                3,
                "2026-04-10T00:00:00+00:00",
                tags=["learning", "pi"],
            )

            routed = route_task(workspace, started["session_id"], "fix typo")
            self.assertNotIn("learned:successful-pi-execution", routed["matched_rule_ids"])


if __name__ == "__main__":
    unittest.main()
