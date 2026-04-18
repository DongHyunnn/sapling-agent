from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.api.handlers import handle_envelope
from sapling.core.policy.router import route_task
from sapling.core.sessions.lifecycle import start_session
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import create_routing_decision, create_session, create_task, resolve_workspace


class SidecarExplainTests(unittest.TestCase):
    def test_decision_explain_returns_contract_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")

            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_explain",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "decision.explain",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"run_id": routed["run_id"]},
                },
                workspace,
            )
            self.assertTrue(response["ok"])
            self.assertEqual(response["payload"]["decision_id"], routed["decision_id"])

    def test_decision_explain_by_decision_id_returns_same_run_context(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")

            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_explain_decision_id",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "decision.explain",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"decision_id": routed["decision_id"]},
                },
                workspace,
            )
            self.assertTrue(response["ok"])
            self.assertEqual(response["payload"]["decision_id"], routed["decision_id"])
            self.assertEqual(response["payload"]["run_id"], routed["run_id"])

    def test_decision_explain_returns_decision_not_explainable_without_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)

            workspace_record = resolve_workspace(conn, workspace, create_if_missing=True)
            session = create_session(conn, workspace_record["id"])
            task = create_task(conn, workspace_record["id"], session["id"], "fix typo")
            decision = create_routing_decision(
                conn,
                workspace_record["id"],
                session["id"],
                task["id"],
                "seed",
                "pi",
                "simple_task_low_risk",
                0.7,
            )

            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_explain_decision_not_explainable",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "decision.explain",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"decision_id": decision["id"]},
                },
                workspace,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "decision_not_explainable")

    def test_decision_explain_returns_run_not_resolved_when_run_points_to_missing_decision(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")

            conn = open_db(default_db_path(workspace))
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("DELETE FROM routing_decisions WHERE id = ?", (routed["decision_id"],))
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")

            response = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_explain_run_not_resolved",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "decision.explain",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"run_id": routed["run_id"]},
                },
                workspace,
            )
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "run_not_resolved")


if __name__ == "__main__":
    unittest.main()
