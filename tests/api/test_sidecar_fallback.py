from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.api.handlers import handle_envelope
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_fallback_event, create_session, resolve_workspace


class SidecarFallbackTests(unittest.TestCase):
    def test_fallback_get_and_respond_use_real_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            session = create_session(conn, workspace_record["id"])
            event = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")

            listed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_fallback_get",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "fallback.get",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {},
                },
                workspace,
            )
            self.assertTrue(listed["ok"])
            self.assertEqual(len(listed["payload"]["items"]), 1)

            responded = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_fallback_respond",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "fallback.respond",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"event_id": event["id"], "user_action": "approve"},
                },
                workspace,
            )
            self.assertTrue(responded["ok"])
            self.assertEqual(responded["payload"]["status"], "approved")

    def test_fallback_get_rejects_invalid_status_filter(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            resolve_workspace(conn, workspace)
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_bad_fallback_filter",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "fallback.get",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"status": ["bogus"]},
                },
                workspace,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "invalid_fallback_filter")


if __name__ == "__main__":
    unittest.main()
