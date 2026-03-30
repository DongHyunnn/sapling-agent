from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.db import open_db
from sapling.storage.migrate import apply_migrations
from sapling.storage.repositories import (
    create_session,
    create_task,
    get_resume_snapshot,
    resolve_workspace,
    write_resume_snapshot,
)


class RepositoryTests(unittest.TestCase):
    def test_workspace_session_task_and_resume_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            session = create_session(conn, workspace["id"])
            task = create_task(conn, workspace["id"], session["id"], "Bootstrap Sapling workspace")
            snapshot = write_resume_snapshot(
                conn,
                workspace_id=workspace["id"],
                session_id=session["id"],
                resume_reason="manual_resume",
                task_summary=task["title"],
                recommended_next_steps=["Run sapling resume"],
            )

            loaded = get_resume_snapshot(conn, workspace["id"])

            self.assertTrue(workspace["created"])
            self.assertTrue(session["created"])
            self.assertTrue(snapshot["id"].startswith("snap_"))
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded["selected_session_id"], session["id"])
            self.assertEqual(loaded["task_summary"], "Bootstrap Sapling workspace")
            self.assertEqual(loaded["recommended_next_steps"], ["Run sapling resume"])


if __name__ == "__main__":
    unittest.main()
