from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.learning.prune import apply_decay
from sapling.storage import apply_migrations, open_db
from sapling.storage.repositories import create_candidate_skill, list_candidate_skills, resolve_workspace


class PruneTests(unittest.TestCase):
    def test_apply_decay_marks_low_occurrence_candidates_stale(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace = base / "workspace"
            workspace.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            create_candidate_skill(conn, workspace_record["id"], "Fallback approval flow", "candidate", 0.52, 3)

            updated = apply_decay(conn, workspace_record["id"])
            listed = list_candidate_skills(conn, workspace_record["id"])
            self.assertEqual(updated, 1)
            self.assertEqual(listed[0]["status"], "stale")
            self.assertAlmostEqual(listed[0]["confidence"], 0.47)


if __name__ == "__main__":
    unittest.main()
