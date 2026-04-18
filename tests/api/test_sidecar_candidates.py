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
                    "payload": {"candidate_id": candidate["id"], "action": "promote", "revision": candidate["revision"], "note": "ship it"},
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

    def test_candidates_review_promote_requires_note_to_match_contract(self) -> None:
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

    def test_candidates_review_accepts_documented_payload_without_hidden_fields(self) -> None:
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
                    "request_id": "req_candidates_review_documented_payload",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"candidate_id": candidate["id"], "action": "promote", "revision": candidate["revision"], "note": "ship it"},
                },
                workspace,
            )
            self.assertTrue(reviewed["ok"])
            self.assertEqual(reviewed["payload"]["candidate_id"], candidate["id"])
            self.assertEqual(reviewed["payload"]["new_status"], "promoted")

    def test_candidates_review_malformed_revision_returns_stable_contract_error(self) -> None:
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
                    "request_id": "req_candidates_review_bad_revision",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"candidate_id": candidate["id"], "action": "promote", "revision": "not-an-integer", "note": "ship it"},
                },
                workspace,
            )

            self.assertFalse(reviewed["ok"])
            self.assertEqual(reviewed["error"]["code"], "candidate_revision_conflict")
            self.assertEqual(reviewed["error"]["message"], "candidate_revision_conflict")

    def test_candidates_review_boolean_revision_returns_stable_contract_error(self) -> None:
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
                    "request_id": "req_candidates_review_bool_revision",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"candidate_id": candidate["id"], "action": "promote", "revision": True, "note": "ship it"},
                },
                workspace,
            )

            self.assertFalse(reviewed["ok"])
            self.assertEqual(reviewed["error"]["code"], "candidate_revision_conflict")
            self.assertEqual(reviewed["error"]["message"], "candidate_revision_conflict")

    def test_candidates_review_stale_revision_returns_candidate_revision_conflict(self) -> None:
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
                    "request_id": "req_candidates_review_current_revision",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"candidate_id": candidate["id"], "action": "dismiss", "revision": candidate["revision"], "note": "not reusable enough"},
                },
                workspace,
            )
            self.assertTrue(reviewed["ok"])
            self.assertEqual(reviewed["payload"]["new_status"], "dismissed")

            stale_review = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_review_stale_revision",
                    "timestamp": "2026-04-01T00:00:02+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"candidate_id": candidate["id"], "action": "dismiss", "revision": candidate["revision"], "note": "retry stale review"},
                },
                workspace,
            )

            self.assertFalse(stale_review["ok"])
            self.assertEqual(stale_review["error"]["code"], "candidate_revision_conflict")
            self.assertEqual(stale_review["error"]["message"], "candidate_revision_conflict")

    def test_candidates_list_defaults_to_active_review_queue(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            create_candidate_skill(conn, workspace_record["id"], "Active candidate", "candidate", 0.8, 3)
            create_candidate_skill(conn, workspace_record["id"], "Needs review", "review_pending", 0.7, 2)
            create_candidate_skill(conn, workspace_record["id"], "Already promoted", "promoted", 0.9, 4)
            create_candidate_skill(conn, workspace_record["id"], "Already dismissed", "dismissed", 0.6, 2)
            create_candidate_skill(conn, workspace_record["id"], "Went stale", "stale", 0.4, 1)

            listed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_default_queue",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "candidates.list",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {},
                },
                workspace,
            )

            self.assertTrue(listed["ok"])
            self.assertEqual(
                [item["status"] for item in listed["payload"]["items"]],
                ["candidate", "review_pending"],
            )

    def test_candidates_list_visible_review_queue_is_capped_to_ten_items(self) -> None:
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

            listed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_default_queue_capped",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "candidates.list",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {},
                },
                workspace,
            )

            self.assertTrue(listed["ok"])
            self.assertEqual(len(listed["payload"]["items"]), 10)
            self.assertEqual(listed["payload"]["items"][0]["title"], "Active candidate 0")
            self.assertNotIn("Active candidate 10", [item["title"] for item in listed["payload"]["items"]])

    def test_candidates_list_explicit_filtered_query_is_not_capped_like_default_review_queue(self) -> None:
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

            listed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_filtered_queue_uncapped",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "candidates.list",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"status": ["candidate"]},
                },
                workspace,
            )

            self.assertTrue(listed["ok"])
            self.assertEqual(len(listed["payload"]["items"]), 12)
            self.assertEqual(listed["payload"]["items"][0]["title"], "Candidate-only item 0")
            self.assertIn("Candidate-only item 11", [item["title"] for item in listed["payload"]["items"]])

    def test_candidates_review_defer_via_sidecar_preserves_status_and_audit_details(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            candidate = create_candidate_skill(
                conn,
                workspace_record["id"],
                "Fallback approval flow",
                "review_pending",
                0.7,
                2,
                promotion_note="keep existing note",
            )

            reviewed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_review_defer",
                    "timestamp": "2026-04-01T00:00:01+00:00",
                    "type": "candidates.review",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {
                        "candidate_id": candidate["id"],
                        "action": "defer",
                        "revision": candidate["revision"],
                        "note": "need more evidence",
                    },
                },
                workspace,
            )

            self.assertTrue(reviewed["ok"])
            self.assertEqual(reviewed["payload"], {"candidate_id": candidate["id"], "new_status": "review_pending"})

            listed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_candidates_list_after_defer",
                    "timestamp": "2026-04-01T00:00:02+00:00",
                    "type": "candidates.list",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {},
                },
                workspace,
            )
            self.assertTrue(listed["ok"])
            self.assertEqual(len(listed["payload"]["items"]), 1)
            self.assertEqual(listed["payload"]["items"][0]["revision"], candidate["revision"] + 1)
            self.assertEqual(listed["payload"]["items"][0]["status"], "review_pending")

            row = conn.execute("SELECT revision, promotion_note, dismissal_reason FROM candidate_skills WHERE id = ?", (candidate["id"],)).fetchone()
            self.assertIsNotNone(row)
            assert row is not None
            self.assertEqual(row["revision"], candidate["revision"] + 1)
            self.assertEqual(row["promotion_note"], "keep existing note")
            self.assertIsNone(row["dismissal_reason"])

            event = conn.execute(
                "SELECT payload_json FROM events WHERE event_type = 'candidate_skill.reviewed' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            self.assertIsNotNone(event)
            assert event is not None
            payload = event["payload_json"]
            self.assertIn('"action": "defer"', payload)
            self.assertIn('"previous_status": "review_pending"', payload)
            self.assertIn('"new_status": "review_pending"', payload)
            self.assertIn('"note": "need more evidence"', payload)


if __name__ == "__main__":
    unittest.main()
