from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.api.handlers import handle_envelope
from sapling.api.protocol import SUPPORTED_REQUEST_TYPES


class SidecarContractTests(unittest.TestCase):
    def test_supported_request_types_match_current_cli_led_contract_boundary(self) -> None:
        self.assertEqual(
            SUPPORTED_REQUEST_TYPES,
            {
                "session.start",
                "resume.get",
                "doctor.get",
                "session.focus",
                "workspace.pin_primary",
                "checkpoint.create",
                "fallback.get",
                "decision.explain",
                "fallback.respond",
                "candidates.list",
                "candidates.review",
            },
        )

    def test_invalid_request_returns_contract_error(self) -> None:
        response = handle_envelope({"version": "v1", "request_id": "req_1", "timestamp": "now", "type": "unknown", "payload": {}}, Path.cwd())
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "unsupported_request_type")

    def test_task_submit_request_type_remains_unsupported(self) -> None:
        response = handle_envelope(
            {
                "version": "v1",
                "request_id": "req_submit",
                "timestamp": "now",
                "type": "task.submit",
                "payload": {},
            },
            Path.cwd(),
        )
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "unsupported_request_type")

    def test_non_object_payload_returns_invalid_request(self) -> None:
        response = handle_envelope({"version": "v1", "request_id": "req_bad_payload", "timestamp": "now", "type": "doctor.get", "payload": "bad"}, Path.cwd())
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "invalid_request")

    def test_session_start_returns_contract_shaped_success(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}} ,
                },
                workspace,
            )
            self.assertTrue(response["ok"])
            self.assertEqual(response["request_id"], "req_start")
            self.assertEqual(response["type"], "session.start.result")
            self.assertIn("session_id", response["payload"])

    def test_doctor_get_returns_sqlite_hardening_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}},
                },
                workspace,
            )
            self.assertTrue(started["ok"])

            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_doctor",
                    "timestamp": "2026-03-31T00:00:01+00:00",
                    "type": "doctor.get",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {},
                },
                workspace,
            )
            self.assertTrue(response["ok"])
            self.assertEqual(response["payload"]["sqlite_hardening"]["journal_mode"], "wal")
            self.assertTrue(response["payload"]["sqlite_hardening"]["busy_timeout_configured"])
            self.assertTrue(response["payload"]["sqlite_hardening"]["ok"])

    def test_resume_get_does_not_create_workspace_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_resume",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "resume.get",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"resume_reason": "reopen"},
                },
                None,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "workspace_not_found")
            self.assertFalse((workspace / ".sapling" / "state.db").exists())

    def test_conflicting_workspace_identity_returns_ambiguity(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}},
                },
                workspace,
            )
            self.assertTrue(started["ok"])
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_resume",
                    "timestamp": "2026-03-31T00:00:01+00:00",
                    "type": "resume.get",
                    "workspace_ref": {"path_alias": str(workspace), "workspace_id": "ws_wrong"},
                    "payload": {"resume_reason": "reopen"},
                },
                None,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "workspace_ambiguous")

    def test_payload_workspace_ref_overrides_envelope_when_reconcilable(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "workspace_ref": {"path_alias": str(workspace / "wrong")},
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}},
                },
                workspace,
            )
            self.assertTrue(started["ok"])

    def test_workspace_id_only_resume_uses_server_context(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}},
                },
                workspace,
            )
            self.assertTrue(started["ok"])
            workspace_id = started["payload"]["workspace_ref"]["workspace_id"]
            session_id = started["payload"]["session_id"]

            resumed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_resume_by_id",
                    "timestamp": "2026-03-31T00:00:01+00:00",
                    "type": "resume.get",
                    "workspace_ref": {"workspace_id": workspace_id},
                    "payload": {"resume_reason": "reopen", "session_id": session_id},
                },
                workspace,
            )
            self.assertTrue(resumed["ok"])
            self.assertEqual(resumed["payload"]["selected_session_id"], session_id)
            self.assertNotIn("selected_session_id", resumed["payload"]["snapshot"])

    def test_canonical_workspace_id_wins_over_stale_alias_in_bound_sidecar(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}},
                },
                workspace,
            )
            self.assertTrue(started["ok"])
            workspace_id = started["payload"]["workspace_ref"]["workspace_id"]
            session_id = started["payload"]["session_id"]

            resumed = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_resume",
                    "timestamp": "2026-03-31T00:00:01+00:00",
                    "type": "resume.get",
                    "workspace_ref": {"workspace_id": workspace_id, "path_alias": str(workspace / "stale")},
                    "payload": {"resume_reason": "reopen", "session_id": session_id},
                },
                workspace,
            )
            self.assertTrue(resumed["ok"])
            self.assertEqual(resumed["payload"]["selected_session_id"], session_id)

    def test_host_alias_only_is_not_supported_in_this_slice(self) -> None:
        response = handle_envelope(
            {
                "version": "v1",
                "request_id": "req_host_alias",
                "timestamp": "2026-03-31T00:00:00+00:00",
                "type": "resume.get",
                "workspace_ref": {"host_alias": "opencode:workspace:123"},
                "payload": {"resume_reason": "reopen"},
            },
            None,
        )
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "workspace_ambiguous")

    def test_session_start_attach_only_returns_workspace_attach_failed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_attach_only",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}, "workspace_attach": "attach_only"},
                },
                workspace,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "workspace_attach_failed")

    def test_conflicting_canonical_id_does_not_create_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_bad_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"workspace_id": "ws_wrong", "path_alias": str(workspace)}},
                },
                workspace,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "workspace_ambiguous")
            self.assertFalse((workspace / ".sapling" / "state.db").exists())

    def test_unbound_conflicting_canonical_start_does_not_create_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_bad_start_unbound",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"workspace_id": "ws_wrong", "path_alias": str(workspace)}},
                },
                None,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "workspace_ambiguous")
            self.assertFalse((workspace / ".sapling" / "state.db").exists())

    def test_invalid_resume_reason_returns_typed_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}},
                },
                workspace,
            )
            self.assertTrue(started["ok"])
            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_bad_reason",
                    "timestamp": "2026-03-31T00:00:01+00:00",
                    "type": "resume.get",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"resume_reason": "bad_reason"},
                },
                None,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "invalid_resume_reason")

    def test_resume_get_distinguishes_missing_session_from_missing_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_start",
                    "timestamp": "2026-03-31T00:00:00+00:00",
                    "type": "session.start",
                    "payload": {"workspace_ref": {"path_alias": str(workspace)}},
                },
                workspace,
            )
            self.assertTrue(started["ok"])
            missing_session = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_missing_session",
                    "timestamp": "2026-03-31T00:00:01+00:00",
                    "type": "resume.get",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"resume_reason": "reopen", "session_id": "sess_missing"},
                },
                None,
            )
            self.assertFalse(missing_session["ok"])
            self.assertEqual(missing_session["error"]["code"], "session_not_found")


if __name__ == "__main__":
    unittest.main()
