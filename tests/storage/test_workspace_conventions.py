from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.db import open_db
from sapling.storage.migrate import apply_migrations
from sapling.storage.repositories.workspace_conventions import (
    list_workspace_conventions,
    upsert_workspace_convention,
)
from sapling.storage.repositories.workspaces import resolve_workspace


class WorkspaceConventionTests(unittest.TestCase):
    def test_upsert_and_list_workspace_conventions(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            upsert_workspace_convention(
                conn,
                workspace["id"],
                "explicit-fallback",
                "Use explicit fallback",
                "durable",
                0.95,
                4,
                "2026-03-31T00:00:00+00:00",
                contradiction_count=0,
                source_session_ids=["sess_1", "sess_2"],
                confirmed_by_user=True,
                tags=["trust"],
            )

            items = list_workspace_conventions(conn, workspace["id"])
            self.assertEqual(len(items), 1)
            self.assertTrue(items[0]["confirmed_by_user"])
            self.assertEqual(items[0]["tags"], ["trust"])
            self.assertEqual(items[0]["key"], "explicit-fallback")

    def test_upsert_normalizes_duplicate_keys(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            upsert_workspace_convention(
                conn,
                workspace["id"],
                "Explicit Fallback",
                "Use explicit fallback",
                "candidate",
                0.6,
                1,
                "2026-03-31T00:00:00+00:00",
            )
            upsert_workspace_convention(
                conn,
                workspace["id"],
                " explicit   fallback ",
                "Use explicit fallback",
                "durable",
                0.9,
                3,
                "2026-04-01T00:00:00+00:00",
            )

            items = list_workspace_conventions(conn, workspace["id"])
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["status"], "durable")


if __name__ == "__main__":
    unittest.main()
