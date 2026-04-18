from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sapling.core.sessions.lifecycle import load_session, resume_session, start_session, submit_task
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import complete_runtime_run
from sapling.storage.repositories import list_candidate_skills, list_workspace_conventions


class SessionLifecycleTests(unittest.TestCase):
    def test_start_load_and_resume_session(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            started = start_session(workspace, "Lifecycle bootstrap")
            self.assertTrue(started["workspace_created"])

            loaded = load_session(workspace, started["session_id"])
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded["id"], started["session_id"])

            resumed = resume_session(workspace)
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["selected_session_id"], started["session_id"])
            self.assertLessEqual(len(resumed["recommended_next_steps"]), 3)

    def test_resume_session_does_not_create_missing_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "missing"
            workspace.mkdir()
            resumed = resume_session(workspace)
            self.assertIsNone(resumed)

    def test_reuse_active_does_not_create_new_bootstrap_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            first = start_session(workspace, "First title")
            second = start_session(workspace, "Second title", reuse_active=True)

            self.assertFalse(second["session_created"])
            self.assertEqual(second["session_id"], first["session_id"])
            self.assertEqual(second["task_id"], first["task_id"])
            self.assertEqual(second["snapshot_id"], first["snapshot_id"])

            resumed = resume_session(workspace)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], "First title")

    def test_submit_task_routes_executes_and_writes_resume_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')

            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertTrue(submitted.get("host_brokered_execution"))
            self.assertIn("host-brokered pi execution", str(submitted["outcome_summary"]))
            self.assertIn("edited notes.txt", str(submitted["outcome_summary"]))
            self.assertTrue(str(submitted["task_id"]).startswith("task_"))
            self.assertTrue(str(submitted["run_id"]).startswith("run_"))

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'append "beta" to notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertIn(submitted["run_id"], resumed["last_active_artifacts"])
            self.assertTrue(any(str(submitted["run_id"]) in step for step in resumed["recommended_next_steps"]))
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_round_trips_spaced_changed_file_path_into_last_active_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            (docs_dir / "my notes.txt").write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'append "beta" to docs/my notes.txt')

            self.assertEqual(submitted["status"], "succeeded")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'append "beta" to docs/my notes.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/my notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_replace_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'replace "beta" with "gamma" in notes.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "alpha\ngamma\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'replace "beta" with "gamma" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_write_create_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'write "alpha\nbeta\n" to docs/new.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((docs_dir / "new.txt").read_text(encoding="utf-8"), "alpha\nbeta\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'write "alpha\nbeta\n" to docs/new.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/new.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_overwrite_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nbeta\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'overwrite notes.txt with "gamma\n"')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "gamma\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'overwrite notes.txt with "gamma\n"')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_delete_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'delete notes.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertFalse(target_file.exists())

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'delete notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_rename_updates_resume_visible_files_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'rename notes.txt to renamed.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertFalse(source_file.exists())
            self.assertEqual((workspace / "renamed.txt").read_text(encoding="utf-8"), "alpha\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'rename notes.txt to renamed.txt')
            self.assertEqual(resumed["last_active_files"], ["renamed.txt", "notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_move_updates_resume_visible_files_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'move notes.txt to docs/moved.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertFalse(source_file.exists())
            self.assertEqual((workspace / "docs" / "moved.txt").read_text(encoding="utf-8"), "alpha\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'move notes.txt to docs/moved.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/moved.txt", "notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_copy_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'copy notes.txt to docs/copied.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(source_file.read_text(encoding="utf-8"), "alpha\n")
            self.assertEqual((workspace / "docs" / "copied.txt").read_text(encoding="utf-8"), "alpha\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'copy notes.txt to docs/copied.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/copied.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_insert_before_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'insert "beta\n" before "omega\n" in notes.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\nbeta\nomega\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'insert "beta\n" before "omega\n" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_replace_all_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\nalpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'replace all "alpha" with "beta" in notes.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "beta\nomega\nbeta\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'replace all "alpha" with "beta" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_prepend_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'prepend "beta\n" to notes.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "beta\nalpha\nomega\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'prepend "beta\n" to notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_section_replace_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("BEGIN\nold body\nEND\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "BEGIN\nnew body\nEND\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_insert_after_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'insert "beta\n" after "alpha\n" in notes.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\nbeta\nomega\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'insert "beta\n" after "alpha\n" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_insert_before_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            target_file = workspace / "notes.txt"
            target_file.write_text("alpha\nomega\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'insert "beta\n" before "omega\n" in notes.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "alpha\nbeta\nomega\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'insert "beta\n" before "omega\n" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_copy_updates_resume_visible_file_and_latest_pi_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            source_file = workspace / "notes.txt"
            source_file.write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'copy notes.txt to docs/copied.txt')

            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual(source_file.read_text(encoding="utf-8"), "alpha\n")
            self.assertEqual((workspace / "docs" / "copied.txt").read_text(encoding="utf-8"), "alpha\n")

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'copy notes.txt to docs/copied.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/copied.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_resume_session_surfaces_latest_pi_execution_even_when_steps_are_truncated(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_id = started["workspace_id"]
            _ = conn.execute(
                "UPDATE resume_snapshots SET recommended_next_steps = ? WHERE id = ?",
                (
                    '["step-1", "step-2", "step-3", "step-4", "step-5"]',
                    conn.execute(
                        "SELECT id FROM resume_snapshots WHERE workspace_id = ? AND session_id = ? ORDER BY snapshot_timestamp DESC, id DESC LIMIT 1",
                        (workspace_id, started["session_id"]),
                    ).fetchone()["id"],
                ),
            )
            conn.commit()

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["recommended_next_steps"], ["step-1", "step-2", "step-3"])
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "succeeded",
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_task_distills_growth_artifacts_after_repeated_success(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            (workspace / "todo.txt").write_text("one\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            _ = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')
            _ = submit_task(workspace, started["session_id"], 'append "two" to todo.txt')

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            conventions = list_workspace_conventions(conn, started["workspace_id"])
            candidates = list_candidate_skills(conn, started["workspace_id"], ["candidate"])

            self.assertTrue(any(item["key"] == "successful-pi-execution" for item in conventions))
            self.assertTrue(any(item["title"] == "Repeated successful Pi execution" for item in candidates))

    def test_submit_task_leaves_non_pi_runs_pending_and_resumable(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], "multi-file architecture refactor")

            self.assertEqual(submitted["selected_runtime"], "omo")
            self.assertEqual(submitted["status"], "pending")
            self.assertIsNone(submitted["outcome_summary"])

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], "multi-file architecture refactor")
            self.assertIn(submitted["run_id"], resumed["last_active_artifacts"])
            self.assertTrue(any("Execution not started because routed runtime is omo" == blocker for blocker in resumed["blockers"]))

    def test_submit_task_blocks_ambiguous_pi_request_with_open_questions(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            started = start_session(workspace, "Bootstrap")
            submitted = submit_task(workspace, started["session_id"], "fix typo")
            open_questions = submitted.get("open_questions")

            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "blocked_on_user")
            self.assertTrue(submitted.get("blocked_on_user"))
            self.assertIsNotNone(open_questions)
            self.assertEqual(
                open_questions,
                [
                    "Which workspace file should Sapling change for 'fix typo'?",
                    "What exact text edit should Pi apply?",
                ],
            )

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertTrue(resumed["blocked_on_user"])
            self.assertEqual(resumed["task_summary"], "fix typo")
            self.assertEqual(resumed["open_questions"], open_questions)
            self.assertEqual(resumed["last_active_files"], [])
            self.assertIn(submitted["run_id"], resumed["last_active_artifacts"])
            self.assertIn("Waiting for user clarification before Pi execution starts", resumed["blockers"])
            self.assertIsNone(resumed["latest_pi_execution"])

    def test_submit_task_records_failed_pi_run_and_resume_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            _ = (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")

            def _fail_after_runtime_finalizes(workspace_path: Path, run_id: str) -> None:
                conn = open_db(default_db_path(workspace_path))
                apply_migrations(conn)
                _ = complete_runtime_run(conn, run_id, "failed", outcome_summary="bridge_capability_mismatch")
                raise ValueError("bridge_capability_mismatch")

            with patch("sapling.core.sessions.lifecycle.run_pi_task", side_effect=_fail_after_runtime_finalizes):
                submitted = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')

            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "failed")
            self.assertEqual(submitted["outcome_summary"], "bridge_capability_mismatch")
            self.assertNotIn("host_brokered_execution", submitted)

            resumed = resume_session(workspace, started["session_id"])
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], 'append "beta" to notes.txt')
            self.assertIn(submitted["run_id"], resumed["last_active_artifacts"])
            self.assertIn("Execution failed with bridge_capability_mismatch", resumed["blockers"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": "failed",
                    "outcome_summary": "bridge_capability_mismatch",
                },
            )

    def test_submit_task_does_not_refinalize_failed_pi_run_after_runtime_marks_it_failed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            _ = (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")

            def _fail_after_runtime_finalizes(workspace_path: Path, run_id: str) -> None:
                conn = open_db(default_db_path(workspace_path))
                apply_migrations(conn)
                _ = complete_runtime_run(conn, run_id, "failed", outcome_summary="bridge_capability_mismatch")
                raise ValueError("bridge_capability_mismatch")

            with (
                patch("sapling.core.sessions.lifecycle.run_pi_task", side_effect=_fail_after_runtime_finalizes),
                patch("sapling.core.sessions.lifecycle.complete_runtime_run") as complete_mock,
            ):
                submitted = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')

            complete_mock.assert_not_called()
            self.assertEqual(submitted["status"], "failed")
            self.assertEqual(submitted["outcome_summary"], "bridge_capability_mismatch")

    def test_submit_task_does_not_create_learning_artifacts_for_non_qualifying_runs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            _ = (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            started = start_session(workspace, "Bootstrap")
            _ = submit_task(workspace, started["session_id"], "multi-file architecture refactor")
            with patch("sapling.core.sessions.lifecycle.run_pi_task", side_effect=ValueError("bridge_capability_mismatch")) as run_pi_mock:
                _ = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')

            run_pi_mock.assert_called_once()

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            conventions = list_workspace_conventions(conn, started["workspace_id"])
            candidates = list_candidate_skills(conn, started["workspace_id"], ["candidate", "review_pending", "stale", "promoted", "dismissed"])

            self.assertEqual(conventions, [])
            self.assertEqual(candidates, [])


if __name__ == "__main__":
    unittest.main()
