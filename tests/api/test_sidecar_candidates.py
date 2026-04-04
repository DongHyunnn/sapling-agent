from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.api.handlers import handle_envelope
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_candidate_skill, resolve_workspace


class SidecarCandidateTests(unittest.TestCase):
    def test_candidates_list_and_review_use_real_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            candidate = create_candidate_skill(conn, workspace_record["id"], "Fallback approval flow", "candidate", 0.7, 2)

            listed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_get",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "candidates.list",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"status": ["candidate"]},
                },
                workspace,
            )
            self.assertTrue(listed["ok"])
            self.assertEqual(len(listed["payload"]["items"]), 1)

            reviewed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_review",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"candidate_id": candidate["id"], "action": "promote", "revision": candidate["revision"], "note": "ship it", "confirmed_by_user": True},
                },
                workspace,
            )
            self.assertTrue(reviewed["ok"])
            self.assertEqual(reviewed["payload"]["new_status"], "promoted")

    def test_candidates_list_rejects_invalid_status_filter(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            resolve_workspace(conn, workspace)
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_bad_candidate_filter",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "candidates.list",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"status": ["bogus"]},
                },
                workspace,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "invalid_candidate_filter")

    def test_candidates_review_requires_explicit_promotion_note(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            candidate = create_candidate_skill(conn, workspace_record["id"], "Fallback approval flow", "candidate", 0.7, 2)

            reviewed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_review_missing_note",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"candidate_id": candidate["id"], "action": "promote", "revision": candidate["revision"]},
                },
                workspace,
            )
            self.assertFalse(reviewed["ok"])
            self.assertEqual(reviewed["error"]["code"], "invalid_candidate_action")

    def test_candidates_review_requires_user_confirmation_for_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            candidate = create_candidate_skill(conn, workspace_record["id"], "Fallback approval flow", "candidate", 0.7, 2)

            reviewed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_review_missing_confirmation",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"candidate_id": candidate["id"], "action": "promote", "revision": candidate["revision"], "note": "ship it", "confirmed_by_user": False},
                },
                workspace,
            )
            self.assertFalse(reviewed["ok"])
            self.assertEqual(reviewed["error"]["code"], "invalid_candidate_action")


if __name__ == "__main__":
    unittest.main()
