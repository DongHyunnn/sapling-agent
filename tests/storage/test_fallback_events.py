from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.db import open_db
from sapling.storage.migrate import apply_migrations
from sapling.storage.repositories.fallback_events import (
    create_fallback_event,
    list_fallback_events,
    respond_fallback_event,
)
from sapling.storage.repositories.sessions import create_session
from sapling.storage.repositories.workspaces import resolve_workspace


class FallbackEventTests(unittest.TestCase):
    def test_create_list_and_respond_fallback_event(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace_path = base / "workspace"
            workspace_path.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)

            workspace = resolve_workspace(conn, workspace_path)
            session = create_session(conn, workspace["id"])
            created = create_fallback_event(
                conn,
                workspace["id"],
                session["id"],
                "host_capability_missing",
                proposed_action="delegate_to_host",
            )
            listed = list_fallback_events(conn, workspace["id"], ["pending"])
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["event_type"], "fallback_required")

            approved = respond_fallback_event(conn, workspace["id"], created["id"], "approve")
            self.assertEqual(approved["status"], "approved")
            self.assertEqual(approved["next_action"], "delegate_to_host")

            history_count = conn.execute(
                "SELECT COUNT(*) AS count FROM events WHERE event_type IN ('fallback_required', 'fallback_approved')"
            ).fetchone()["count"]
            self.assertEqual(history_count, 2)

            with self.assertRaisesRegex(ValueError, "fallback_already_resolved"):
                respond_fallback_event(conn, workspace["id"], created["id"], "reject")


if __name__ == "__main__":
    unittest.main()
