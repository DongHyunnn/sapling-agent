from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.policy.router import route_task
from sapling.core.sessions.lifecycle import start_session
from sapling.evals.replay import replay_fixture
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_candidate_skill, create_fallback_event, create_session, resolve_workspace, respond_fallback_event, review_candidate_skill


class ReplayTests(unittest.TestCase):
    def test_replay_resume_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            fixture = {
                "fixture_id": "fx_resume",
                "fixture_type": "resume",
                "input_refs": {"session_id": started["session_id"]},
                "frozen_ids": {"session_id": started["session_id"]},
                "frozen_timestamps": {},
                "expected_outputs": {"selected_session_id": started["session_id"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_resume_fixture_honors_expected_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_resume_error",
                "fixture_type": "resume",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
                "expected_errors": {"code": "resume_not_available"},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_routing_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")
            fixture = {
                "fixture_id": "fx_routing",
                "fixture_type": "routing",
                "input_refs": {"run_id": routed["run_id"]},
                "frozen_ids": {"run_id": routed["run_id"]},
                "frozen_timestamps": {},
                "expected_outputs": {"decision_id": routed["decision_id"], "reason_code": routed["reason_code"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_runtime_handoff_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "multi-file architecture refactor")
            fixture = {
                "fixture_id": "fx_handoff",
                "fixture_type": "runtime_handoff",
                "input_refs": {"decision_id": routed["decision_id"]},
                "frozen_ids": {"decision_id": routed["decision_id"]},
                "frozen_timestamps": {},
                "expected_outputs": {"decision_id": routed["decision_id"], "selected_mode": "grove", "selected_runtime": "omo"},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_bridge_capability_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_bridge",
                "fixture_type": "bridge_capability",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"enabled": {"pi": True, "omo": False}},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_extension_safety_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_extension_safety",
                "fixture_type": "extension_safety",
                "input_refs": {
                    "capabilities": {
                        "pi": {
                            "bridge_id": "pi",
                            "host_family": "opencode",
                            "transport": "loopback-http",
                            "capability_kinds": ["command"],
                            "host_brokered_execution": True,
                            "enabled": True,
                            "contributions": [
                                {
                                    "contribution_id": "bad-1",
                                    "bridge_id": "pi",
                                    "kind": "invalid_kind",
                                    "name": "bad",
                                    "enabled": True,
                                    "entry_ref": None,
                                    "allowed_tools": [],
                                    "notes": None,
                                }
                            ],
                        }
                    }
                },
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
                "expected_errors": {"code": "bridge_capability_mismatch"},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_extension_safety_fixture_handles_missing_ownership_claims(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_extension_missing_claims",
                "fixture_type": "extension_safety",
                "input_refs": {
                    "capabilities": {
                        "pi": {
                            "bridge_id": "pi",
                            "host_family": "opencode",
                            "transport": "loopback-http",
                            "capability_kinds": ["command"],
                            "host_brokered_execution": True,
                            "enabled": True,
                            "contributions": [
                                {
                                    "contribution_id": "missing-claims",
                                    "bridge_id": "pi",
                                    "kind": "command",
                                    "name": "ok",
                                    "enabled": True,
                                    "entry_ref": None,
                                    "allowed_tools": [],
                                    "notes": None,
                                }
                            ],
                        }
                    }
                },
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("unexpected_success", result["mismatches"])

    def test_replay_fixture_detects_frozen_id_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            fixture = {
                "fixture_id": "fx_resume_frozen",
                "fixture_type": "resume",
                "input_refs": {"session_id": started["session_id"]},
                "frozen_ids": {"session_id": "sess_wrong"},
                "frozen_timestamps": {},
                "expected_outputs": {"selected_session_id": started["session_id"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("frozen_id:session_id", result["mismatches"])

    def test_replay_fallback_fixture_checks_statuses(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            session = create_session(conn, workspace_record["id"])
            fallback = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], fallback["id"], "approve")
            fixture = {
                "fixture_id": "fx_fallback",
                "fixture_type": "fallback",
                "input_refs": {"status": ["approved"]},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"count": 1, "statuses": ["approved"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_candidate_fixture_checks_status_and_revision(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            candidate = create_candidate_skill(conn, workspace_record["id"], "Fallback approval flow", "candidate", 0.7, 2)
            updated = review_candidate_skill(conn, workspace_record["id"], candidate["id"], "promote", candidate["revision"], note="ship it")
            fixture = {
                "fixture_id": "fx_candidate",
                "fixture_type": "candidate_lifecycle",
                "input_refs": {"status": ["promoted"]},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"count": 1, "statuses": ["promoted"], "revisions": [updated["revision"]]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])


if __name__ == "__main__":
    unittest.main()
