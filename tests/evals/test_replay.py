from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.policy.router import route_task
from sapling.core.sessions.lifecycle import start_session
from sapling.evals.replay import replay_fixture
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_candidate_skill, create_fallback_event, create_session, resolve_workspace, respond_fallback_event, review_candidate_skill
from sapling.storage.repositories.workspaces import workspace_id_for_path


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
                "frozen_ids": {"selected_session_id": started["session_id"]},
                "frozen_timestamps": {},
                "expected_outputs": {"selected_session_id": started["session_id"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])
            self.assertTrue(result["ok"])
            self.assertEqual(result["fixture_type"], "resume")

    def test_replay_resume_fixture_rejects_fixture_input_echo_for_frozen_session_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            fixture = {
                "fixture_id": "fx_resume_input_echo",
                "fixture_type": "resume",
                "input_refs": {"session_id": started["session_id"]},
                "frozen_ids": {"session_id": started["session_id"]},
                "frozen_timestamps": {},
                "expected_outputs": {"selected_session_id": started["session_id"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("frozen_id:session_id", result["mismatches"])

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

    def test_replay_resume_expected_error_rejects_frozen_input_echo(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_resume_error_frozen_echo",
                "fixture_type": "resume",
                "input_refs": {
                    "session_id": "sess_missing",
                    "snapshot_timestamp": "2026-01-02T03:04:05Z",
                },
                "frozen_ids": {"session_id": "sess_missing"},
                "frozen_timestamps": {"snapshot_timestamp": "2026-01-02T03:04:05Z"},
                "expected_outputs": {},
                "expected_errors": {"code": "resume_not_available"},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertEqual(
                result["mismatches"],
                ["frozen_id:session_id", "frozen_timestamp:snapshot_timestamp"],
            )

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

    def test_replay_alias_resolution_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            fixture = {
                "fixture_id": "fx_alias",
                "fixture_type": "alias_resolution",
                "input_refs": {"workspace_id": started["workspace_id"]},
                "frozen_ids": {"workspace_id": started["workspace_id"]},
                "frozen_timestamps": {},
                "expected_outputs": {"workspace_id": started["workspace_id"], "path_alias": str(workspace.resolve())},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_alias_resolution_fixture_detects_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            start_session(workspace, "Bootstrap")
            fixture = {
                "fixture_id": "fx_alias_bad",
                "fixture_type": "alias_resolution",
                "input_refs": {"workspace_id": "ws_wrong"},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
                "expected_errors": {"code": "workspace_ambiguous"},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_alias_resolution_fixture_requires_frozen_workspace_id_for_creation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_alias_create_missing_frozen",
                "fixture_type": "alias_resolution",
                "input_refs": {"create_if_missing": True},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"path_alias": str(workspace.resolve())},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("frozen_ids.workspace_id", result["mismatches"])

    def test_replay_alias_resolution_fixture_allows_frozen_workspace_id_for_creation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            expected_workspace_id = workspace_id_for_path(workspace)
            fixture = {
                "fixture_id": "fx_alias_create_frozen",
                "fixture_type": "alias_resolution",
                "input_refs": {"create_if_missing": True},
                "frozen_ids": {"workspace_id": expected_workspace_id},
                "frozen_timestamps": {},
                "expected_outputs": {"workspace_id": expected_workspace_id, "path_alias": str(workspace.resolve())},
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

    def test_replay_runtime_handoff_fixture_honors_expected_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            start_session(workspace, "Bootstrap")
            fixture = {
                "fixture_id": "fx_handoff_error",
                "fixture_type": "runtime_handoff",
                "input_refs": {"decision_id": "dec_missing"},
                "frozen_ids": {"decision_id": "dec_missing"},
                "frozen_timestamps": {},
                "expected_outputs": {},
                "expected_errors": {"code": "decision_not_found"},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])
            self.assertEqual(result["mismatches"], [])
            self.assertTrue(result["ok"])
            self.assertEqual(result["fixture_type"], "runtime_handoff")

    def test_replay_bridge_capability_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_bridge",
                "fixture_type": "bridge_capability",
                "input_refs": {
                    "capabilities": {
                        "pi": {
                            "bridge_id": "pi",
                            "host_family": "opencode",
                            "transport": "loopback-http",
                            "capability_kinds": ["command"],
                            "host_brokered_execution": True,
                            "enabled": True,
                            "contributions": [],
                        },
                        "omo": {
                            "bridge_id": "omo",
                            "host_family": "opencode",
                            "transport": "loopback-http",
                            "capability_kinds": ["agent"],
                            "host_brokered_execution": True,
                            "enabled": False,
                            "contributions": [],
                        },
                    }
                },
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"enabled": {"pi": True, "omo": False}},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_bridge_capability_fixture_rejects_live_config_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_bridge_live_config",
                "fixture_type": "bridge_capability",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"enabled": {"pi": True, "omo": False}},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("input_refs.capabilities", result["mismatches"])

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
                "expected_errors": {"code": "bridge_capability_mismatch"},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_replay_extension_safety_fixture_shapes_missing_capabilities(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_extension_missing_capabilities",
                "fixture_type": "extension_safety",
                "input_refs": {},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertEqual(result["fixture_type"], "extension_safety")
            self.assertEqual(result["mismatches"], ["input_refs.capabilities"])

    def test_replay_fixture_detects_frozen_id_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            fixture = {
                "fixture_id": "fx_resume_frozen",
                "fixture_type": "resume",
                "input_refs": {"session_id": started["session_id"]},
                "frozen_ids": {"selected_session_id": "sess_wrong"},
                "frozen_timestamps": {},
                "expected_outputs": {"selected_session_id": started["session_id"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("frozen_id:selected_session_id", result["mismatches"])

    def test_replay_resume_fixture_asserts_frozen_snapshot_timestamp(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            resumed = replay_fixture(
                {
                    "fixture_id": "fx_resume_seed",
                    "fixture_type": "resume",
                    "input_refs": {"session_id": started["session_id"]},
                    "frozen_ids": {"selected_session_id": started["session_id"]},
                    "frozen_timestamps": {},
                    "expected_outputs": {"selected_session_id": started["session_id"]},
                },
                workspace,
            )
            self.assertTrue(resumed["passed"])

            from sapling.core.sessions.lifecycle import resume_session

            surface = resume_session(workspace, started["session_id"])
            assert surface is not None
            fixture = {
                "fixture_id": "fx_resume_timestamp",
                "fixture_type": "resume",
                "input_refs": {"session_id": started["session_id"]},
                "frozen_ids": {"selected_session_id": started["session_id"]},
                "frozen_timestamps": {"snapshot_timestamp": surface["snapshot_timestamp"]},
                "expected_outputs": {
                    "selected_session_id": started["session_id"],
                    "snapshot_timestamp": surface["snapshot_timestamp"],
                },
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])
            self.assertEqual(result["mismatches"], [])
            self.assertTrue(result["ok"])
            self.assertEqual(result["fixture_type"], "resume")

    def test_readback_fallback_fixture_checks_statuses(self) -> None:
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
                "fixture_type": "fallback_readback",
                "input_refs": {"status": ["approved"]},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"count": 1, "statuses": ["approved"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_readback_fallback_fixture_asserts_frozen_event_id_from_replayed_record(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            session = create_session(conn, workspace_record["id"])
            first_fallback = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], first_fallback["id"], "approve")
            second_fallback = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], second_fallback["id"], "approve")
            fixture = {
                "fixture_id": "fx_fallback_frozen_event_id",
                "fixture_type": "fallback_readback",
                "input_refs": {"status": ["approved"], "event_id": first_fallback["id"]},
                "frozen_ids": {"event_id": first_fallback["id"]},
                "frozen_timestamps": {},
                "expected_outputs": {"count": 2, "statuses": ["approved", "approved"]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("frozen_id:event_id", result["mismatches"])

    def test_readback_candidate_fixture_checks_status_and_revision(self) -> None:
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
                "fixture_type": "candidate_lifecycle_readback",
                "input_refs": {"status": ["promoted"]},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"count": 1, "statuses": ["promoted"], "revisions": [updated["revision"]]},
            }
            result = replay_fixture(fixture, workspace)
            self.assertTrue(result["passed"])

    def test_readback_candidate_fixture_asserts_frozen_candidate_id_from_replayed_record(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            first_candidate = create_candidate_skill(conn, workspace_record["id"], "Fallback approval flow", "candidate", 0.7, 2)
            first_promoted = review_candidate_skill(
                conn,
                workspace_record["id"],
                first_candidate["id"],
                "promote",
                first_candidate["revision"],
                note="ship it",
            )
            second_candidate = create_candidate_skill(conn, workspace_record["id"], "Routing cleanup", "candidate", 0.8, 3)
            second_promoted = review_candidate_skill(
                conn,
                workspace_record["id"],
                second_candidate["id"],
                "promote",
                second_candidate["revision"],
                note="ship it",
            )
            fixture = {
                "fixture_id": "fx_candidate_frozen_candidate_id",
                "fixture_type": "candidate_lifecycle_readback",
                "input_refs": {"status": ["promoted"], "candidate_id": first_promoted["id"]},
                "frozen_ids": {"candidate_id": first_promoted["id"]},
                "frozen_timestamps": {},
                "expected_outputs": {
                    "count": 2,
                    "statuses": ["promoted", "promoted"],
                    "revisions": [second_promoted["revision"], first_promoted["revision"]],
                },
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("frozen_id:candidate_id", result["mismatches"])

    def test_replay_contract_rejects_legacy_readback_fixture_names(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            fixture = {
                "fixture_id": "fx_fallback_legacy",
                "fixture_type": "fallback",
                "input_refs": {"status": ["approved"]},
                "frozen_ids": {},
                "frozen_timestamps": {},
                "expected_outputs": {"count": 0, "statuses": []},
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("fixture_type", result["mismatches"])

    def test_replay_submit_flow_fixture_is_outside_replay_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            fixture = {
                "fixture_id": "fx_submit_flow",
                "fixture_type": "submit_flow",
                "input_refs": {
                    "session_id": started["session_id"],
                    "prior_tasks": ["fix typo", "fix another typo"],
                    "task_summary": "fix third typo",
                },
                "frozen_ids": {"session_id": started["session_id"]},
                "frozen_timestamps": {},
                "expected_outputs": {
                    "status": "succeeded",
                    "selected_runtime": "pi",
                    "reason_code": "history_supports_default",
                    "task_summary": "fix third typo",
                    "resume_has_current_run": True,
                    "resume_recommends_current_explain": True,
                    "explain_matches_run": True,
                    "explain_matches_decision": True,
                    "has_learned_pi_rule": True,
                },
            }
            result = replay_fixture(fixture, workspace)
            self.assertFalse(result["passed"])
            self.assertIn("fixture_type", result["mismatches"])


if __name__ == "__main__":
    unittest.main()
