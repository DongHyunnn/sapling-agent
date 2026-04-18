from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.learning.distill import distill_outcome
from sapling.core.policy.router import route_task
from sapling.core.runtime.pi_runtime import run_pi_task
from sapling.core.sessions.lifecycle import start_session, submit_task
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import (
    complete_runtime_run,
    create_candidate_skill,
    create_fallback_event,
    create_routing_decision,
    create_session,
    create_runtime_run,
    create_task,
    list_candidate_skills,
    list_workspace_conventions,
    review_candidate_skill,
    resolve_workspace,
    respond_fallback_event,
    upsert_workspace_convention,
)


class DistillTests(unittest.TestCase):
    def _seed_append_targets(self, workspace: Path, *relative_paths: str) -> None:
        for relative_path in relative_paths:
            target_path = workspace / relative_path
            target_path.parent.mkdir(parents=True, exist_ok=True)
            _ = target_path.write_text("seed\n", encoding="utf-8")

    def test_distill_outcome_requires_repeated_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace = base / "workspace"
            workspace.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            session = create_session(conn, workspace_record["id"])
            fallback = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], fallback["id"], "approve")

            result = distill_outcome(conn, workspace_record["id"])
            self.assertFalse(result["created"])

            fallback_two = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], fallback_two["id"], "approve")
            result = distill_outcome(conn, workspace_record["id"])
            self.assertTrue(result["created"])

    def test_distill_outcome_creates_growth_artifacts_from_successful_pi_runs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            self._seed_append_targets(workspace, "notes.txt", "todo.txt", "draft.txt")
            started = start_session(workspace, "Bootstrap")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)

            workspace_record = resolve_workspace(conn, workspace)
            first = route_task(workspace, started["session_id"], 'append "beta" to notes.txt')
            _ = run_pi_task(workspace, first["run_id"])
            second = route_task(workspace, started["session_id"], 'append "two" to todo.txt')
            _ = run_pi_task(workspace, second["run_id"])

            result = distill_outcome(conn, workspace_record["id"])
            self.assertTrue(result["created"])

            conventions = list_workspace_conventions(conn, workspace_record["id"])
            candidates = list_candidate_skills(conn, workspace_record["id"], ["candidate"])
            self.assertEqual(len(conventions), 1)
            self.assertEqual(conventions[0]["key"], "successful-pi-execution")
            self.assertEqual(conventions[0]["status"], "candidate")
            self.assertEqual(conventions[0]["evidence_count"], 2)
            self.assertEqual(len(candidates), 1)
            self.assertEqual(candidates[0]["title"], "Repeated successful Pi execution")
            self.assertEqual(candidates[0]["occurrence_count"], 2)
            self.assertEqual(candidates[0]["evidence_ids"], [first["run_id"], second["run_id"]])

            repeated = distill_outcome(conn, workspace_record["id"])
            self.assertFalse(repeated["created"])
            self.assertEqual(len(list_workspace_conventions(conn, workspace_record["id"])), 1)
            self.assertEqual(len(list_candidate_skills(conn, workspace_record["id"], ["candidate"])), 1)

            third = route_task(workspace, started["session_id"], 'append "three" to draft.txt')
            _ = run_pi_task(workspace, third["run_id"])
            reinforced = distill_outcome(conn, workspace_record["id"])
            self.assertTrue(reinforced["created"])

            updated_conventions = list_workspace_conventions(conn, workspace_record["id"])
            updated_candidates = list_candidate_skills(conn, workspace_record["id"], ["candidate"])
            self.assertEqual(updated_conventions[0]["evidence_count"], 3)
            self.assertEqual(updated_candidates[0]["occurrence_count"], 3)
            self.assertEqual(updated_candidates[0]["evidence_ids"], [first["run_id"], second["run_id"], third["run_id"]])

    def test_distill_outcome_ignores_synthetic_succeeded_pi_runs_without_changed_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)

            workspace_record = resolve_workspace(conn, workspace)
            for index in range(2):
                task = create_task(conn, workspace_record["id"], started["session_id"], f"synthetic task {index}")
                decision = create_routing_decision(
                    conn,
                    workspace_record["id"],
                    started["session_id"],
                    task["id"],
                    "sapling",
                    "pi",
                    "history_supports_default",
                    0.8,
                )
                run = create_runtime_run(
                    conn,
                    workspace_record["id"],
                    started["session_id"],
                    task["id"],
                    decision["id"],
                    "sapling",
                    "pi",
                )
                _ = complete_runtime_run(conn, run["id"], "succeeded", outcome_summary="synthetic ok")

            result = distill_outcome(conn, workspace_record["id"])

            self.assertFalse(result["created"])
            self.assertEqual(list_workspace_conventions(conn, workspace_record["id"]), [])
            self.assertEqual(list_candidate_skills(conn, workspace_record["id"], ["candidate"]), [])

    def test_distill_outcome_preserves_reviewed_candidate_state_during_reinforcement(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            self._seed_append_targets(workspace, "notes.txt", "todo.txt", "draft.txt")
            started = start_session(workspace, "Bootstrap")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)

            workspace_record = resolve_workspace(conn, workspace)
            created = create_candidate_skill(
                conn,
                workspace_record["id"],
                "Repeated successful Pi execution",
                "candidate",
                0.65,
                2,
                evidence_ids=["run_old_1", "run_old_2"],
                source_session_ids=["sess_old"],
            )
            promoted = review_candidate_skill(conn, workspace_record["id"], created["id"], "promote", created["revision"], note="keep using pi")

            first = route_task(workspace, started["session_id"], 'append "beta" to notes.txt')
            _ = run_pi_task(workspace, first["run_id"])
            second = route_task(workspace, started["session_id"], 'append "two" to todo.txt')
            _ = run_pi_task(workspace, second["run_id"])
            third = route_task(workspace, started["session_id"], 'append "three" to draft.txt')
            _ = run_pi_task(workspace, third["run_id"])

            result = distill_outcome(conn, workspace_record["id"])
            self.assertTrue(result["created"])

            candidates = list_candidate_skills(conn, workspace_record["id"], ["candidate", "review_pending", "promoted", "dismissed", "stale"])
            self.assertEqual(len(candidates), 1)
            self.assertEqual(candidates[0]["id"], promoted["id"])
            self.assertEqual(candidates[0]["status"], "promoted")
            self.assertEqual(candidates[0]["promotion_note"], "keep using pi")
            self.assertEqual(candidates[0]["occurrence_count"], 3)
            self.assertEqual(candidates[0]["evidence_ids"], ["run_old_1", "run_old_2", first["run_id"], second["run_id"], third["run_id"]])
            self.assertEqual(candidates[0]["source_session_ids"], ["sess_old", started["session_id"]])

    def test_distill_outcome_does_not_recreate_dismissed_fallback_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace = base / "workspace"
            workspace.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace_record = resolve_workspace(conn, workspace)
            session = create_session(conn, workspace_record["id"])
            created = create_candidate_skill(
                conn,
                workspace_record["id"],
                "Explicit fallback approval flow",
                "candidate",
                0.65,
                2,
                summary="Pattern distilled from approved fallback events.",
            )
            dismissed = review_candidate_skill(conn, workspace_record["id"], created["id"], "dismiss", created["revision"], note="not reusable")

            fallback = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], fallback["id"], "approve")
            repeated = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], repeated["id"], "approve")

            result = distill_outcome(conn, workspace_record["id"])
            self.assertFalse(result["created"])

            candidates = list_candidate_skills(conn, workspace_record["id"], ["candidate", "review_pending", "promoted", "dismissed", "stale"])
            self.assertEqual(len(candidates), 1)
            self.assertEqual(candidates[0]["id"], dismissed["id"])
            self.assertEqual(candidates[0]["status"], "dismissed")
            self.assertEqual(candidates[0]["dismissal_reason"], "not reusable")

    def test_distill_outcome_reactivates_stale_convention_to_durable(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            self._seed_append_targets(workspace, "notes.txt", "todo.txt", "draft.txt", "review.txt")
            started = start_session(workspace, "Bootstrap")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)

            workspace_record = resolve_workspace(conn, workspace)
            upsert_workspace_convention(
                conn,
                workspace_record["id"],
                "successful-pi-execution",
                "Recent lightweight Pi tasks have succeeded consistently in this workspace.",
                "stale",
                0.52,
                2,
                "2026-04-10T00:00:00+00:00",
                source_session_ids=["sess_old"],
                tags=["learning", "pi"],
            )

            _ = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')
            _ = submit_task(workspace, started["session_id"], 'append "two" to todo.txt')
            _ = submit_task(workspace, started["session_id"], 'append "three" to draft.txt')

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            conventions = list_workspace_conventions(conn, workspace_record["id"])
            self.assertEqual(len(conventions), 1)
            self.assertEqual(conventions[0]["status"], "durable")
            self.assertGreaterEqual(conventions[0]["confidence"], 0.80)
            self.assertEqual(conventions[0]["evidence_count"], 3)
            self.assertIn(started["session_id"], conventions[0]["source_session_ids"])
            self.assertIn("learning", conventions[0]["tags"])
            self.assertIn("pi", conventions[0]["tags"])

            fourth = route_task(workspace, started["session_id"], 'append "review" to review.txt')
            self.assertIn("learned:successful-pi-execution", fourth["matched_rule_ids"])

    def test_distill_outcome_does_not_reactivate_retired_learned_convention(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            self._seed_append_targets(workspace, "notes.txt", "todo.txt", "draft.txt")
            started = start_session(workspace, "Bootstrap")
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)

            workspace_record = resolve_workspace(conn, workspace)
            upsert_workspace_convention(
                conn,
                workspace_record["id"],
                "successful-pi-execution",
                "Recent lightweight Pi tasks have succeeded consistently in this workspace.",
                "retired",
                0.74,
                2,
                "2026-04-10T00:00:00+00:00",
                source_session_ids=["sess_old"],
                tags=["learning", "manual-retired"],
            )

            _ = submit_task(workspace, started["session_id"], 'append "beta" to notes.txt')
            _ = submit_task(workspace, started["session_id"], 'append "two" to todo.txt')
            third = submit_task(workspace, started["session_id"], 'append "three" to draft.txt')

            conventions = list_workspace_conventions(conn, workspace_record["id"])
            self.assertEqual(len(conventions), 1)
            self.assertEqual(conventions[0]["status"], "retired")
            self.assertEqual(conventions[0]["evidence_count"], 3)
            self.assertEqual(conventions[0]["source_session_ids"], ["sess_old", started["session_id"]])
            self.assertEqual(conventions[0]["tags"], ["learning", "manual-retired", "pi"])
            self.assertNotIn("learned:successful-pi-execution", third["matched_rule_ids"])


if __name__ == "__main__":
    unittest.main()
