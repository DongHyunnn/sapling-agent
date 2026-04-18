from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from typing import Any

from sapling.api.handlers import handle_envelope
from sapling.cli import main


def _run(argv: list[str]) -> tuple[int, dict[str, Any]]:
    buffer = StringIO()
    with redirect_stdout(buffer):
        code = main(argv)
    return code, json.loads(buffer.getvalue())


class CliSmokeTests(unittest.TestCase):
    def test_start_resume_and_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            code, start = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)
            self.assertTrue(start["workspace_created"])
            self.assertTrue(start["session_created"])

            code, resumed = _run(["resume", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["selected_session_id"], start["session_id"])
            self.assertEqual(resumed["task_summary"], "Bootstrap Sapling workspace")
            self.assertEqual(resumed["snapshot_id"], start["snapshot_id"])

            code, doctor = _run(["doctor", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertTrue(doctor["ok"])
            self.assertEqual(doctor["db_status"], "ok")
            self.assertEqual(doctor["migration_status"], "ok")
            self.assertEqual(doctor["sqlite_hardening"]["journal_mode"], "wal")
            self.assertTrue(doctor["sqlite_hardening"]["busy_timeout_configured"])
            self.assertTrue(doctor["sqlite_hardening"]["ok"])

    def test_focus_pin_and_checkpoint_flow(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            code, first = _run(["start", "--workspace", str(workspace), "--title", "First session"])
            self.assertEqual(code, 0)

            code, second = _run(["start", "--workspace", str(workspace), "--title", "Second session"])
            self.assertEqual(code, 0)

            first_session_id = str(first["session_id"])
            second_session_id = str(second["session_id"])

            code, focused = _run(["focus", "--workspace", str(workspace), "--session-id", first_session_id])
            self.assertEqual(code, 0)
            self.assertTrue(focused["focused"])

            code, resumed = _run(["resume", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["selected_session_id"], first_session_id)

            code, pinned = _run(["pin-primary", "--workspace", str(workspace), "--session-id", second_session_id, "--action", "set"])
            self.assertEqual(code, 0)
            self.assertTrue(pinned["pinned"])

            code, resumed = _run(["resume", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["selected_session_id"], second_session_id)

            code, unpinned = _run(["pin-primary", "--workspace", str(workspace), "--action", "clear"])
            self.assertEqual(code, 0)
            self.assertFalse(unpinned["pinned"])

            code, checkpoint = _run(["checkpoint", "--workspace", str(workspace), "--session-id", first_session_id, "--reason", "manual"])
            self.assertEqual(code, 0)
            self.assertTrue(str(checkpoint["checkpoint_id"]).startswith("chk_"))

            code, resumed = _run(["resume", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["selected_session_id"], second_session_id)

    def test_submit_command_executes_pi_and_updates_resume(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'append "beta" to notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertTrue(submitted["host_brokered_execution"])
            self.assertIn("host-brokered pi execution", submitted["outcome_summary"])
            self.assertIn("edited notes.txt", submitted["outcome_summary"])

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'append "beta" to notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertIn(submitted["run_id"], resumed["last_active_artifacts"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_round_trips_spaced_changed_file_path_into_resume(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            docs_dir = workspace / "docs"
            docs_dir.mkdir()
            (docs_dir / "my notes.txt").write_text("alpha\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'append "beta" to docs/my notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["status"], "succeeded")

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'append "beta" to docs/my notes.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/my notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_replace_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'replace "beta" with "gamma" in notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "alpha\ngamma\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'replace "beta" with "gamma" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_write_create_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'write "alpha\nbeta\n" to docs/new.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "docs" / "new.txt").read_text(encoding="utf-8"), "alpha\nbeta\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'write "alpha\nbeta\n" to docs/new.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/new.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_overwrite_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'overwrite notes.txt with "gamma\n"',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "gamma\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'overwrite notes.txt with "gamma\n"')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_delete_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'delete notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertFalse((workspace / "notes.txt").exists())

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'delete notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_rename_updates_resume_visible_files_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'rename notes.txt to renamed.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertFalse((workspace / "notes.txt").exists())
            self.assertEqual((workspace / "renamed.txt").read_text(encoding="utf-8"), "alpha\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'rename notes.txt to renamed.txt')
            self.assertEqual(resumed["last_active_files"], ["renamed.txt", "notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_move_updates_resume_visible_files_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'move notes.txt to docs/moved.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertFalse((workspace / "notes.txt").exists())
            self.assertEqual((workspace / "docs" / "moved.txt").read_text(encoding="utf-8"), "alpha\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'move notes.txt to docs/moved.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/moved.txt", "notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_copy_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'copy notes.txt to docs/copied.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertEqual((workspace / "docs" / "copied.txt").read_text(encoding="utf-8"), "alpha\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'copy notes.txt to docs/copied.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/copied.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_insert_before_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'insert "beta\n" before "omega\n" in notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "alpha\nbeta\nomega\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'insert "beta\n" before "omega\n" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_replace_all_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\nalpha\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'replace all "alpha" with "beta" in notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "beta\nomega\nbeta\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'replace all "alpha" with "beta" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_prepend_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'prepend "beta\n" to notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "beta\nalpha\nomega\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'prepend "beta\n" to notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_section_replace_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("BEGIN\nold body\nEND\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "BEGIN\nnew body\nEND\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_insert_after_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'insert "beta\n" after "alpha\n" in notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "alpha\nbeta\nomega\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'insert "beta\n" after "alpha\n" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_insert_before_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'insert "beta\n" before "omega\n" in notes.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "alpha\nbeta\nomega\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'insert "beta\n" before "omega\n" in notes.txt')
            self.assertEqual(resumed["last_active_files"], ["notes.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_submit_command_copy_updates_resume_visible_file_and_explain_stays_contract_shaped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    'copy notes.txt to docs/copied.txt',
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(submitted["selected_runtime"], "pi")
            self.assertEqual(submitted["status"], "succeeded")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertEqual((workspace / "docs" / "copied.txt").read_text(encoding="utf-8"), "alpha\n")

            code, explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["run_id"], submitted["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

            code, resumed = _run(["resume", "--workspace", str(workspace), "--session-id", str(started["session_id"])])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["task_summary"], 'copy notes.txt to docs/copied.txt')
            self.assertEqual(resumed["last_active_files"], ["docs/copied.txt"])
            self.assertEqual(
                resumed["latest_pi_execution"],
                {
                    "run_id": submitted["run_id"],
                    "status": submitted["status"],
                    "outcome_summary": submitted["outcome_summary"],
                },
            )

    def test_explain_cli_matches_api_payload_when_api_uses_decision_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            code, started = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)

            code, submitted = _run(
                [
                    "submit",
                    "fix typo",
                    "--workspace",
                    str(workspace),
                    "--session-id",
                    str(started["session_id"]),
                ]
            )
            self.assertEqual(code, 0)

            code, cli_explained = _run(["explain", str(submitted["run_id"]), "--workspace", str(workspace)])
            self.assertEqual(code, 0)

            api_explained = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_explain_decision_id",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "decision.explain",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"decision_id": submitted["decision_id"]},
                },
                workspace,
            )
            self.assertTrue(api_explained["ok"])
            self.assertEqual(api_explained["payload"], cli_explained)

    def test_submit_command_returns_typed_error_for_missing_session(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            code, error = _run(["submit", "fix typo", "--workspace", str(workspace), "--session-id", "sess_missing"])
            self.assertEqual(code, 1)
            self.assertEqual(error["error"]["code"], "session_not_found")

    def test_focus_command_does_not_create_workspace_state_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            code, error = _run(["focus", "--workspace", str(workspace), "--session-id", "sess_missing"])
            self.assertEqual(code, 1)
            self.assertEqual(error["error"]["code"], "workspace_not_found")
            self.assertFalse((workspace / ".sapling" / "state.db").exists())


if __name__ == "__main__":
    unittest.main()
