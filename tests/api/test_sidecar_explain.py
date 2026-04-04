from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.api.handlers import handle_envelope
from sapling.core.policy.router import route_task
from sapling.core.sessions.lifecycle import start_session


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


if __name__ == "__main__":
    unittest.main()
