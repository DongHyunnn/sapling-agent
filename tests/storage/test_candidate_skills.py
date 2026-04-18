from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.db import open_db
from sapling.storage.migrate import apply_migrations
from sapling.storage.repositories.candidate_skills import (
    create_candidate_skill,
    list_candidate_skills,
    review_candidate_skill,
    upsert_candidate_skill,
)
from sapling.storage.repositories.workspaces import resolve_workspace


class CandidateSkillTests(unittest.TestCase):
    def test_create_list_and_review_candidate_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            created = create_candidate_skill(
                conn,
                workspace["id"],
                "Explicit fallback approval flow",
                "candidate",
                0.74,
                3,
                summary="candidate summary",
                evidence_ids=["ev_1"],
            )

            listed = list_candidate_skills(conn, workspace["id"], ["candidate"])
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["summary"], "candidate summary")

            promoted = review_candidate_skill(conn, workspace["id"], created["id"], "promote", created["revision"], note="ship it")
            self.assertEqual(promoted["status"], "promoted")
            self.assertEqual(promoted["promotion_note"], "ship it")

            event_count = conn.execute(
                "SELECT COUNT(*) AS count FROM events WHERE event_type IN ('candidate_skill.created', 'candidate_skill.reviewed')"
            ).fetchone()["count"]
            self.assertEqual(event_count, 2)

            with self.assertRaisesRegex(ValueError, "candidate_revision_conflict"):
                review_candidate_skill(conn, workspace["id"], created["id"], "dismiss", created["revision"], note="stale")

    def test_upsert_candidate_skill_reinforces_existing_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            created = create_candidate_skill(
                conn,
                workspace["id"],
                "Repeated successful Pi execution",
                "candidate",
                0.65,
                2,
                evidence_ids=["run_1", "run_2"],
                source_session_ids=["sess_1"],
            )

            updated = upsert_candidate_skill(
                conn,
                workspace["id"],
                "Repeated successful Pi execution",
                "candidate",
                0.75,
                3,
                evidence_ids=["run_2", "run_3"],
                source_session_ids=["sess_1", "sess_2"],
            )
            self.assertEqual(updated["id"], created["id"])
            self.assertEqual(updated["occurrence_count"], 3)
            self.assertEqual(updated["confidence"], 0.75)
            self.assertEqual(updated["evidence_ids"], ["run_1", "run_2", "run_3"])
            self.assertEqual(updated["source_session_ids"], ["sess_1", "sess_2"])
            self.assertEqual(updated["revision"], created["revision"] + 1)

    def test_upsert_candidate_skill_does_not_reactivate_stale_candidate_without_new_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            created = create_candidate_skill(
                conn,
                workspace["id"],
                "Repeated successful Pi execution",
                "stale",
                0.47,
                2,
                evidence_ids=["run_1", "run_2"],
                source_session_ids=["sess_1"],
            )

            updated = upsert_candidate_skill(
                conn,
                workspace["id"],
                "Repeated successful Pi execution",
                "candidate",
                0.65,
                2,
                evidence_ids=["run_1", "run_2"],
                source_session_ids=["sess_1"],
            )

            self.assertEqual(updated["id"], created["id"])
            self.assertEqual(updated["status"], "stale")
            self.assertEqual(updated["confidence"], created["confidence"])
            self.assertEqual(updated["occurrence_count"], created["occurrence_count"])
            self.assertEqual(updated["revision"], created["revision"])

    def test_upsert_candidate_skill_preserves_reviewed_status_during_reinforcement(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            created = create_candidate_skill(
                conn,
                workspace["id"],
                "Repeated successful Pi execution",
                "candidate",
                0.65,
                2,
                evidence_ids=["run_1", "run_2"],
                source_session_ids=["sess_1"],
            )
            promoted = review_candidate_skill(conn, workspace["id"], created["id"], "promote", created["revision"], note="ship it")

            updated = upsert_candidate_skill(
                conn,
                workspace["id"],
                "Repeated successful Pi execution",
                "candidate",
                0.8,
                3,
                evidence_ids=["run_3"],
                source_session_ids=["sess_2"],
            )

            self.assertEqual(updated["id"], promoted["id"])
            self.assertEqual(updated["status"], "promoted")
            self.assertEqual(updated["promotion_note"], "ship it")
            self.assertEqual(updated["occurrence_count"], 3)
            self.assertEqual(updated["confidence"], 0.8)
            self.assertEqual(updated["evidence_ids"], ["run_1", "run_2", "run_3"])
            self.assertEqual(updated["source_session_ids"], ["sess_1", "sess_2"])

    def test_review_candidate_skill_rejects_promote_from_stale_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            stale = create_candidate_skill(
                conn,
                workspace["id"],
                "Repeated successful Pi execution",
                "stale",
                0.47,
                2,
                evidence_ids=["run_1", "run_2"],
                source_session_ids=["sess_1"],
            )

            with self.assertRaisesRegex(ValueError, "invalid_candidate_action"):
                review_candidate_skill(conn, workspace["id"], stale["id"], "promote", stale["revision"], note="ship it")

    def test_review_candidate_skill_defer_preserves_status_and_records_audit_details(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            created = create_candidate_skill(
                conn,
                workspace["id"],
                "Repeated successful Pi execution",
                "review_pending",
                0.65,
                2,
                promotion_note="keep existing note",
            )

            deferred = review_candidate_skill(
                conn,
                workspace["id"],
                created["id"],
                "defer",
                created["revision"],
                note="need more evidence",
            )

            self.assertEqual(deferred["status"], "review_pending")
            self.assertEqual(deferred["revision"], created["revision"] + 1)
            self.assertEqual(deferred["promotion_note"], "keep existing note")
            self.assertIsNone(deferred["dismissal_reason"])

            event = conn.execute(
                "SELECT payload_json FROM events WHERE event_type = 'candidate_skill.reviewed' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            self.assertIsNotNone(event)
            payload = event["payload_json"]
            self.assertIn('"action": "defer"', payload)
            self.assertIn('"previous_status": "review_pending"', payload)
            self.assertIn('"new_status": "review_pending"', payload)
            self.assertIn('"note": "need more evidence"', payload)


if __name__ == "__main__":
    unittest.main()
