from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.learning.candidates import list_candidates, review_candidate
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_candidate_skill, resolve_workspace


class CandidateLearningTests(unittest.TestCase):
    def test_review_candidate_promote_requires_note_to_match_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            candidate = create_candidate_skill(conn, workspace_record["id"], "Fallback approval flow", "candidate", 0.7, 2)

            with self.assertRaisesRegex(ValueError, "invalid_candidate_action"):
                review_candidate(conn, workspace_record["id"], candidate["id"], "promote", candidate["revision"])

    def test_list_candidates_defaults_to_active_review_queue_and_caps_visible_results_to_ten(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)

            for index in range(11):
                create_candidate_skill(
                    conn,
                    workspace_record["id"],
                    f"Active candidate {index}",
                    "candidate" if index % 2 == 0 else "review_pending",
                    1.0 - (index * 0.01),
                    index + 1,
                )
            create_candidate_skill(conn, workspace_record["id"], "Promoted candidate", "promoted", 0.99, 20)
            create_candidate_skill(conn, workspace_record["id"], "Stale candidate", "stale", 0.98, 10)

            listed = list_candidates(conn, workspace_record["id"])

            self.assertEqual(len(listed), 10)
            self.assertTrue(all(item["status"] in {"candidate", "review_pending"} for item in listed))
            self.assertEqual(listed[0]["title"], "Active candidate 0")
            self.assertNotIn("Active candidate 10", [item["title"] for item in listed])

    def test_list_candidates_explicit_filtered_query_is_not_capped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)

            for index in range(12):
                create_candidate_skill(
                    conn,
                    workspace_record["id"],
                    f"Candidate-only item {index}",
                    "candidate",
                    1.0 - (index * 0.01),
                    index + 1,
                )

            listed = list_candidates(conn, workspace_record["id"], ["candidate"])

            self.assertEqual(len(listed), 12)
            self.assertTrue(all(item["status"] == "candidate" for item in listed))
            self.assertEqual(listed[0]["title"], "Candidate-only item 0")
            self.assertIn("Candidate-only item 11", [item["title"] for item in listed])


if __name__ == "__main__":
    unittest.main()
