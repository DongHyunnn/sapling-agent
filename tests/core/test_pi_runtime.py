from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sapling.core.policy.router import RoutingResult, route_task
from sapling.core.runtime.pi_runtime import normalize_pi_result, run_pi_task
from sapling.core.sessions.lifecycle import start_session
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_routing_decision, create_runtime_run, create_task, get_runtime_run, resolve_workspace


class PiRuntimeTests(unittest.TestCase):
    def _route_pi_task(self, workspace: Path, task_summary: str) -> RoutingResult:
        started = start_session(workspace, "Bootstrap")
        return route_task(workspace, started["session_id"], task_summary)

    def _create_pending_pi_run(self, workspace: Path, task_summary: str) -> str:
        started = start_session(workspace, "Bootstrap")
        conn = open_db(default_db_path(workspace))
        apply_migrations(conn)
        workspace_record = resolve_workspace(conn, workspace, create_if_missing=False)
        task = create_task(conn, workspace_record["id"], started["session_id"], task_summary)
        decision = create_routing_decision(
            conn,
            workspace_record["id"],
            started["session_id"],
            task["id"],
            "seed",
            "pi",
            "simple_task_low_risk",
            0.7,
        )
        run = create_runtime_run(conn, workspace_record["id"], started["session_id"], task["id"], decision["id"], "seed", "pi")
        return run["id"]

    def test_normalize_pi_result(self) -> None:
        normalized = normalize_pi_result("run_1", "succeeded", "ok")
        self.assertEqual(normalized["run_id"], "run_1")
        self.assertTrue(normalized["host_brokered_execution"])

    def test_run_pi_task_appends_text_to_one_existing_utf8_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'append "beta" to notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\nbeta\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])
            artifact_path = workspace / ".sapling" / "pi-executions" / f"{routed['run_id']}.md"
            self.assertTrue(artifact_path.exists())
            self.assertIn('Task: append "beta" to notes.txt', artifact_path.read_text(encoding="utf-8"))

    def test_run_pi_task_ignores_unrelated_broken_omo_capability(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'append "beta" to notes.txt')

            broken_capabilities = {
                "pi": {
                    "bridge_id": "pi",
                    "host_family": "opencode",
                    "transport": "loopback-http",
                    "capability_kinds": ["command", "hook", "agent", "skill", "mcp_server"],
                    "host_brokered_execution": True,
                    "enabled": True,
                    "contributions": [],
                },
                "omo": {
                    "bridge_id": "omo",
                    "host_family": "opencode",
                    "transport": "loopback-http",
                    "capability_kinds": ["invalid-kind"],
                    "host_brokered_execution": True,
                    "enabled": True,
                    "contributions": [],
                },
            }

            with patch(
                "sapling.bridges.gateway_bridge.capabilities.load_bridge_capabilities",
                return_value=broken_capabilities,
            ):
                result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\nbeta\n")

    def test_run_pi_task_writes_task_coupled_execution_artifact_body(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'append "beta" to notes.txt')

            run_pi_task(workspace, routed["run_id"])

            artifact_path = workspace / ".sapling" / "pi-executions" / f"{routed['run_id']}.md"
            artifact_body = artifact_path.read_text(encoding="utf-8")

            self.assertIn('Requested outcome: append "beta" to notes.txt', artifact_body)
            self.assertIn("Planned Pi handling:", artifact_body)
            self.assertIn("append", artifact_body)
            self.assertNotIn(
                "This thin Pi lane created a durable execution artifact for the routed task.",
                artifact_body,
            )

    def test_run_pi_task_replaces_text_in_one_existing_utf8_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nbeta\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'replace "beta" with "gamma" in notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\ngamma\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_replace_when_old_text_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace "beta" with "gamma" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_replace_text_not_found"):
                run_pi_task(workspace, run_id)

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, run_id)
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "failed")
            self.assertEqual(run["outcome_summary"], "pi_replace_text_not_found")

    def test_run_pi_task_rejects_replace_when_old_text_is_not_unique(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("beta\nbeta\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace "beta" with "gamma" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_replace_text_not_unique"):
                run_pi_task(workspace, run_id)

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, run_id)
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "failed")
            self.assertEqual(run["outcome_summary"], "pi_replace_text_not_unique")

    def test_run_pi_task_allows_single_file_replace_when_filename_contains_and(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            target_file = docs_dir / "this and that.txt"
            target_file.write_text("alpha\nbeta\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'replace "beta" with "gamma" in docs/this and that.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\ngamma\n")
            self.assertIn("edited docs/this and that.txt", result["outcome_summary"])

    def test_run_pi_task_writes_one_new_utf8_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            routed = self._route_pi_task(workspace, 'write "alpha\nbeta\n" to docs/notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual((docs_dir / "notes.txt").read_text(encoding="utf-8"), "alpha\nbeta\n")
            self.assertIn("edited docs/notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_write_when_target_already_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            target_file = docs_dir / "notes.txt"
            target_file.write_text("seed\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'write "alpha\n" to docs/notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_already_exists"):
                run_pi_task(workspace, run_id)

            self.assertEqual(target_file.read_text(encoding="utf-8"), "seed\n")

    def test_run_pi_task_rejects_write_when_parent_directory_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'write "alpha\n" to docs/notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_parent_directory_missing"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_write_when_parent_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = temp_root / "workspace"
            workspace.mkdir()
            outside_dir = temp_root / "outside"
            outside_dir.mkdir()
            (workspace / "escape").symlink_to(outside_dir)
            run_id = self._create_pending_pi_run(workspace, 'write "alpha\n" to escape/notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertFalse((outside_dir / "notes.txt").exists())

    def test_run_pi_task_allows_write_when_filename_contains_and(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            routed = self._route_pi_task(workspace, 'write "alpha\n" to docs/this and that.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual((docs_dir / "this and that.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertIn("edited docs/this and that.txt", result["outcome_summary"])

    def test_run_pi_task_allows_write_when_nested_filename_with_and_is_quoted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            routed = self._route_pi_task(workspace, 'write "alpha\n" to "docs/foo.py and notes.txt"')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual((docs_dir / "foo.py and notes.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertIn("edited docs/foo.py and notes.txt", result["outcome_summary"])

    def test_run_pi_task_allows_write_when_nested_filename_with_or_is_quoted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            routed = self._route_pi_task(workspace, 'write "alpha\n" to "docs/foo.py or notes.txt"')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual((docs_dir / "foo.py or notes.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertIn("edited docs/foo.py or notes.txt", result["outcome_summary"])

    def test_nested_multi_file_write_request_is_not_routed_to_pi(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'write "alpha\n" to docs/foo.py and bar.py')

            self.assertEqual(routed["selected_mode"], "grove")
            self.assertEqual(routed["selected_runtime"], "omo")

    def test_run_pi_task_overwrites_one_existing_utf8_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nbeta\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'overwrite notes.txt with "gamma\n"')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "gamma\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_overwrite_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'overwrite notes.txt with "gamma\n"')

            with self.assertRaisesRegex(ValueError, "pi_target_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_overwrite_when_target_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'overwrite docs with "gamma\n"')

            with self.assertRaisesRegex(ValueError, "pi_target_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_allows_quoted_single_target_overwrite_with_and_in_filename(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            target_file = docs_dir / "foo.py and notes.txt"
            target_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'overwrite "docs/foo.py and notes.txt" with "gamma\n"')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "gamma\n")
            self.assertIn("edited docs/foo.py and notes.txt", result["outcome_summary"])

    def test_run_pi_task_deletes_one_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'delete notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertFalse(target_file.exists())
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_delete_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'delete notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_delete_when_target_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'delete docs')

            with self.assertRaisesRegex(ValueError, "pi_target_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_renames_one_existing_file_within_same_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'rename notes.txt to done.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertFalse(source_file.exists())
            self.assertEqual((workspace / "done.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertIn("edited done.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_rename_when_source_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'rename notes.txt to done.txt')

            with self.assertRaisesRegex(ValueError, "pi_source_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_rename_when_destination_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            (workspace / "done.txt").write_text("seed\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'rename notes.txt to done.txt')

            with self.assertRaisesRegex(ValueError, "pi_destination_already_exists"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_cross_directory_rename(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'rename notes.txt to docs/done.txt')

            with self.assertRaisesRegex(ValueError, "pi_rename_cross_directory_not_supported"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_allows_quoted_single_target_rename_with_and_in_filename(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            source_file = docs_dir / "foo.py and notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'rename "docs/foo.py and notes.txt" to "docs/renamed.txt"')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertFalse(source_file.exists())
            self.assertEqual((docs_dir / "renamed.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertIn("edited docs/renamed.txt", result["outcome_summary"])

    def test_run_pi_task_allows_quoted_single_target_rename_with_to_in_filename(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            source_file = docs_dir / "a to b.txt"
            source_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'rename "docs/a to b.txt" to "docs/renamed.txt"')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertFalse(source_file.exists())
            self.assertEqual((docs_dir / "renamed.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertIn("edited docs/renamed.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_rename_when_destination_is_dangling_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = temp_root / "workspace"
            workspace.mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")
            dangling_target = temp_root / "missing.txt"
            destination = workspace / "renamed.txt"
            destination.symlink_to(dangling_target)
            run_id = self._create_pending_pi_run(workspace, 'rename notes.txt to renamed.txt')

            with self.assertRaisesRegex(ValueError, "pi_destination_already_exists"):
                run_pi_task(workspace, run_id)

            self.assertTrue(destination.is_symlink())
            self.assertTrue(source_file.exists())

    def test_run_pi_task_moves_one_existing_file_to_existing_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'move notes.txt to docs/done.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertFalse(source_file.exists())
            self.assertEqual((workspace / "docs" / "done.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertIn("edited docs/done.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_move_when_destination_parent_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'move notes.txt to docs/done.txt')

            with self.assertRaisesRegex(ValueError, "pi_destination_parent_missing"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_move_when_destination_already_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            (workspace / "docs" / "done.txt").write_text("seed\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'move notes.txt to docs/done.txt')

            with self.assertRaisesRegex(ValueError, "pi_destination_already_exists"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_move_when_destination_parent_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = temp_root / "workspace"
            workspace.mkdir()
            outside_dir = temp_root / "outside"
            outside_dir.mkdir()
            (workspace / "escape").symlink_to(outside_dir)
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'move notes.txt to escape/done.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertTrue((workspace / "notes.txt").exists())
            self.assertFalse((outside_dir / "done.txt").exists())

    def test_run_pi_task_copies_one_existing_utf8_file_to_new_destination(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'copy notes.txt to docs/copied.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertTrue(source_file.exists())
            self.assertEqual(source_file.read_text(encoding="utf-8"), "alpha\n")
            self.assertEqual((workspace / "docs" / "copied.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertIn("edited docs/copied.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_copy_when_source_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'copy notes.txt to docs/copied.txt')

            with self.assertRaisesRegex(ValueError, "pi_source_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_copy_when_source_is_not_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_bytes(b"\xff\xfe\x00")
            run_id = self._create_pending_pi_run(workspace, 'copy notes.txt to docs/copied.txt')

            with self.assertRaisesRegex(ValueError, "pi_execution_failed"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_copy_when_source_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'copy docs to docs/copied.txt')

            with self.assertRaisesRegex(ValueError, "pi_source_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_copy_when_destination_already_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            (workspace / "docs" / "copied.txt").write_text("seed\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'copy notes.txt to docs/copied.txt')

            with self.assertRaisesRegex(ValueError, "pi_destination_already_exists"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_copy_when_destination_parent_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'copy notes.txt to docs/copied.txt')

            with self.assertRaisesRegex(ValueError, "pi_destination_parent_missing"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_copy_when_destination_parent_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = temp_root / "workspace"
            workspace.mkdir()
            outside_dir = temp_root / "outside"
            outside_dir.mkdir()
            (workspace / "escape").symlink_to(outside_dir)
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'copy notes.txt to escape/copied.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertTrue((workspace / "notes.txt").exists())
            self.assertFalse((outside_dir / "copied.txt").exists())

    def test_run_pi_task_inserts_text_after_exact_one_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'insert "beta\n" after "alpha\n" in notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\nbeta\nomega\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_insert_after_when_anchor_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" after "missing\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_anchor_text_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_after_when_anchor_not_unique(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\nalpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" after "alpha" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_anchor_text_not_unique"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_after_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" after "alpha\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_after_when_target_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" after "alpha\n" in docs')

            with self.assertRaisesRegex(ValueError, "pi_target_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_after_when_target_is_not_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_bytes(b"\xff\xfe\x00")
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" after "alpha\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_execution_failed"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_after_when_target_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = temp_root / "workspace"
            workspace.mkdir()
            outside_file = temp_root / "outside.txt"
            outside_file.write_text("alpha\n", encoding="utf-8")
            (workspace / "escape.txt").symlink_to(outside_file)
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" after "alpha\n" in escape.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertEqual(outside_file.read_text(encoding="utf-8"), "alpha\n")

    def test_run_pi_task_inserts_text_before_exact_one_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'insert "beta\n" before "omega\n" in notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\nbeta\nomega\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_insert_before_when_anchor_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" before "missing\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_anchor_text_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_before_when_anchor_not_unique(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("omega\nalpha\nomega\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" before "omega\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_anchor_text_not_unique"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_before_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" before "omega\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_before_when_target_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" before "omega\n" in docs')

            with self.assertRaisesRegex(ValueError, "pi_target_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_before_when_target_is_not_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_bytes(b"\xff\xfe\x00")
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" before "alpha\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_execution_failed"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_insert_before_when_target_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = temp_root / "workspace"
            workspace.mkdir()
            outside_file = temp_root / "outside.txt"
            outside_file.write_text("omega\n", encoding="utf-8")
            (workspace / "escape.txt").symlink_to(outside_file)
            run_id = self._create_pending_pi_run(workspace, 'insert "beta\n" before "omega\n" in escape.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertEqual(outside_file.read_text(encoding="utf-8"), "omega\n")

    def test_run_pi_task_replaces_all_occurrences_in_one_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\nalpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'replace all "alpha" with "beta" in notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "beta\nomega\nbeta\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_replaces_text_between_unique_anchors_in_one_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("BEGIN\nold body\nEND\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "BEGIN\nnew body\nEND\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_section_replace_when_start_anchor_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("BEGIN\nbody\nEND\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace text between "MISSING\n" and "END\n" with "new body\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_start_anchor_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_section_replace_when_end_anchor_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("BEGIN\nbody\nEND\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace text between "BEGIN\n" and "MISSING\n" with "new body\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_end_anchor_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_section_replace_when_start_anchor_not_unique(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("BEGIN\nbody\nBEGIN\nEND\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_start_anchor_not_unique"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_section_replace_when_end_anchor_not_unique(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("BEGIN\nbody\nEND\nEND\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_end_anchor_not_unique"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_section_replace_when_anchor_order_is_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("END\nbody\nBEGIN\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_anchor_order_invalid"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_section_replace_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_section_replace_when_target_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'replace text between "BEGIN\n" and "END\n" with "new body\n" in docs')

            with self.assertRaisesRegex(ValueError, "pi_target_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_section_replace_when_target_is_not_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_bytes(b"\xff\xfe\x00")
            run_id = self._create_pending_pi_run(workspace, 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_execution_failed"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_section_replace_when_target_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            outside_file = temp_root / "outside.txt"
            outside_file.write_text("BEGIN\nbody\nEND\n", encoding="utf-8")
            (workspace / "escape.txt").symlink_to(outside_file)
            run_id = self._create_pending_pi_run(workspace, 'replace text between "BEGIN\n" and "END\n" with "new body\n" in escape.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertEqual(outside_file.read_text(encoding="utf-8"), "BEGIN\nbody\nEND\n")

    def test_run_pi_task_prepends_text_to_existing_utf8_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'prepend "beta\n" to notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "beta\nalpha\nomega\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_prepend_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'prepend "beta\n" to notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_prepend_when_target_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'prepend "beta\n" to docs')

            with self.assertRaisesRegex(ValueError, "pi_target_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_prepend_when_target_is_not_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_bytes(b"\xff\xfe\x00")
            run_id = self._create_pending_pi_run(workspace, 'prepend "beta\n" to notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_execution_failed"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_prepend_when_target_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = temp_root / "workspace"
            workspace.mkdir()
            outside_file = temp_root / "outside.txt"
            outside_file.write_text("alpha\n", encoding="utf-8")
            (workspace / "escape.txt").symlink_to(outside_file)
            run_id = self._create_pending_pi_run(workspace, 'prepend "beta\n" to escape.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertEqual(outside_file.read_text(encoding="utf-8"), "alpha\n")

    def test_run_pi_task_allows_quoted_single_target_prepend_with_and_in_filename(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            target_file = docs_dir / "foo.py and notes.txt"
            target_file.write_text("alpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'prepend "beta\n" to "docs/foo.py and notes.txt"')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "beta\nalpha\n")
            self.assertIn("edited docs/foo.py and notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_replace_all_when_old_text_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("omega\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_replace_text_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_replace_all_when_old_text_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace all "" with "beta" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_replace_text_empty"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_replace_all_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_replace_all_when_target_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in docs')

            with self.assertRaisesRegex(ValueError, "pi_target_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_replace_all_when_target_is_not_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_bytes(b"\xff\xfe\x00")
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_execution_failed"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_replace_all_when_target_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            outside_file = temp_root / "outside.txt"
            outside_file.write_text("alpha\n", encoding="utf-8")
            (workspace / "escape.txt").symlink_to(outside_file)
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in escape.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertEqual(outside_file.read_text(encoding="utf-8"), "alpha\n")

    def test_run_pi_task_replaces_all_occurrences_in_one_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\nalpha\n", encoding="utf-8")
            routed = self._route_pi_task(workspace, 'replace all "alpha" with "beta" in notes.txt')

            result = run_pi_task(workspace, routed["run_id"])

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "beta\nomega\nbeta\n")
            self.assertIn("edited notes.txt", result["outcome_summary"])

    def test_run_pi_task_rejects_replace_all_when_old_text_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("omega\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_replace_text_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_replace_all_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_not_found"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_replace_all_when_target_is_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in docs')

            with self.assertRaisesRegex(ValueError, "pi_target_not_file"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_rejects_replace_all_when_target_is_not_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_bytes(b"\xff\xfe\x00")
            run_id = self._create_pending_pi_run(workspace, 'replace all "alpha" with "beta" in notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_execution_failed"):
                run_pi_task(workspace, run_id)

    def test_run_pi_task_marks_failed_when_target_file_is_not_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_bytes(b"\xff\xfe\x00")
            routed = self._route_pi_task(workspace, 'append "beta" to notes.txt')

            with self.assertRaisesRegex(ValueError, "pi_execution_failed"):
                run_pi_task(workspace, routed["run_id"])

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, routed["run_id"])
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "failed")
            self.assertEqual(run["outcome_summary"], "pi_execution_failed")

    def test_run_pi_task_rejects_ambiguous_target_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            (workspace / "todo.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'append "beta" to notes.txt or todo.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_ambiguous"):
                run_pi_task(workspace, run_id)

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, run_id)
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "failed")
            self.assertEqual(run["outcome_summary"], "pi_target_path_ambiguous")

    def test_run_pi_task_rejects_multi_file_request(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            (workspace / "todo.txt").write_text("alpha\n", encoding="utf-8")
            run_id = self._create_pending_pi_run(workspace, 'append "beta" to notes.txt and todo.txt')

            with self.assertRaisesRegex(ValueError, "pi_multi_file_not_supported"):
                run_pi_task(workspace, run_id)

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, run_id)
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "failed")
            self.assertEqual(run["outcome_summary"], "pi_multi_file_not_supported")

    def test_run_pi_task_rejects_symlink_target_that_resolves_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            workspace = temp_root / "workspace"
            workspace.mkdir()
            outside_file = temp_root / "outside.txt"
            outside_file.write_text("outside\n", encoding="utf-8")
            (workspace / "escape.txt").symlink_to(outside_file)
            run_id = self._create_pending_pi_run(workspace, 'append "beta" to escape.txt')

            with self.assertRaisesRegex(ValueError, "pi_target_path_outside_workspace"):
                run_pi_task(workspace, run_id)

            self.assertEqual(outside_file.read_text(encoding="utf-8"), "outside\n")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            run = get_runtime_run(conn, run_id)
            self.assertIsNotNone(run)
            assert run is not None
            self.assertEqual(run["status"], "failed")
            self.assertEqual(run["outcome_summary"], "pi_target_path_outside_workspace")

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
