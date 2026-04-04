from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.memory.rings_store import search_rings
from sapling.core.memory.roots_store import get_roots_snapshot
from sapling.storage import apply_migrations, open_db
from sapling.storage.repositories import create_checkpoint, create_session, create_task, resolve_workspace, write_resume_snapshot


class MemoryReadPathTests(unittest.TestCase):
    def test_roots_and_rings_read_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)
            workspace = resolve_workspace(conn, workspace_path)
            session = create_session(conn, workspace["id"])
            task = create_task(conn, workspace["id"], session["id"], "memory")
            write_resume_snapshot(
                conn,
                workspace_id=workspace["id"],
                session_id=session["id"],
                resume_reason="manual_resume",
                task_summary=task["title"],
                recommended_next_steps=["next"],
            )
            create_checkpoint(conn, workspace["id"], session["id"], "manual")

            roots = get_roots_snapshot(conn, workspace["id"])
            rings = search_rings(conn, workspace["id"])

            self.assertEqual(roots["workspace_id"], workspace["id"])
            self.assertEqual(len(rings["resume_snapshots"]), 1)
            self.assertEqual(len(rings["checkpoints"]), 1)


if __name__ == "__main__":
    unittest.main()
