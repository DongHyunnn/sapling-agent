from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.policy.explain import explain_decision
from sapling.core.policy.router import route_task
from sapling.core.runtime.pi_runtime import run_pi_task
from sapling.core.sessions.lifecycle import start_session, submit_task
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_routing_decision, create_session, create_task, resolve_workspace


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

    def test_explain_by_run_id_stays_contract_shaped_after_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'append "beta" to notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_replace_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'replace "beta" with "gamma" in notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_write_create_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'write "alpha\nbeta\n" to docs/new.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_overwrite_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'overwrite notes.txt with "gamma\n"')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_delete_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'delete notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_rename_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'rename notes.txt to renamed.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_move_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'move notes.txt to docs/moved.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_copy_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'copy notes.txt to docs/copied.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_insert_after_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'insert "beta\n" after "alpha\n" in notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_insert_before_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'insert "beta\n" before "omega\n" in notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_replace_all_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\nalpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'replace all "alpha" with "beta" in notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_prepend_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'prepend "beta\n" to notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_section_replace_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("BEGIN\nold body\nEND\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_insert_before_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\nomega\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'insert "beta\n" before "omega\n" in notes.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_stays_contract_shaped_after_copy_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "docs").mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], 'copy notes.txt to docs/copied.txt')
            _ = run_pi_task(workspace, routed["run_id"])

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])
            self.assertNotIn("run_status", explained)
            self.assertNotIn("outcome_summary", explained)

    def test_explain_by_run_id_surfaces_learned_rule_ids_through_matched_rules(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "notes.txt").write_text("alpha\n", encoding="utf-8")
            (workspace / "todo.txt").write_text("one\n", encoding="utf-8")
            (workspace / "draft.txt").write_text("first\n", encoding="utf-8")
            started = start_session(workspace, "Bootstrap")
            _ = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')
            _ = submit_task(workspace, started["session_id"], 'append "two" to todo.txt')
            routed = route_task(workspace, started["session_id"], 'append "third" to draft.txt')

            explained = explain_decision(workspace, run_id=routed["run_id"])
            self.assertIn("learned:successful-pi-execution", explained["matched_rule_ids"])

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

    def test_explain_by_decision_id_returns_decision_not_explainable_without_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)

            workspace_record = resolve_workspace(conn, workspace, create_if_missing=True)
            session = create_session(conn, workspace_record["id"])
            task = create_task(conn, workspace_record["id"], session["id"], "fix typo")
            decision = create_routing_decision(
                conn,
                workspace_record["id"],
                session["id"],
                task["id"],
                "seed",
                "pi",
                "simple_task_low_risk",
                0.7,
            )

            with self.assertRaisesRegex(ValueError, "decision_not_explainable"):
                explain_decision(workspace, decision_id=decision["id"])

    def test_explain_by_run_id_returns_run_not_resolved_when_decision_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")

            conn = open_db(default_db_path(workspace))
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("DELETE FROM routing_decisions WHERE id = ?", (routed["decision_id"],))
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")

            with self.assertRaisesRegex(ValueError, "run_not_resolved"):
                explain_decision(workspace, run_id=routed["run_id"])


if __name__ == "__main__":
    unittest.main()
