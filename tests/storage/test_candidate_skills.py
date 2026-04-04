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


if __name__ == "__main__":
    unittest.main()
