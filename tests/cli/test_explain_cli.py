from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from typing import Any

from sapling.api.handlers import handle_envelope
from sapling.cli import main
from sapling.core.sessions.lifecycle import start_session
from sapling.core.policy.router import route_task
from sapling.storage import default_db_path, open_db


def _run(argv: list[str]) -> tuple[int, dict[str, Any]]:
    buffer = StringIO()
    with redirect_stdout(buffer):
        code = main(argv)
    return code, json.loads(buffer.getvalue())


class ExplainCliTests(unittest.TestCase):
    def test_explain_cli_resolves_run_id(self) -> None:
        from sapling.core.policy.router import route_task
        from sapling.core.sessions.lifecycle import start_session

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "fix typo")

            code, explained = _run(["explain", routed["run_id"], "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(explained["decision_id"], routed["decision_id"])
            self.assertEqual(explained["run_id"], routed["run_id"])

    def test_explain_cli_matches_api_error_for_missing_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            code, cli_error = _run(["explain", "run_missing", "--workspace", str(workspace)])
            self.assertEqual(code, 1)

            api_error = handle_envelope(
                {
                    "version": "v1",
                    "request_id": "req_explain_missing_workspace",
                    "timestamp": "2026-04-01T00:00:00+00:00",
                    "type": "decision.explain",
                    "workspace_ref": {"path_alias": str(workspace)},
                    "payload": {"run_id": "run_missing"},
                },
                workspace,
            )
            self.assertFalse(api_error["ok"])

            self.assertEqual(cli_error["error"]["code"], api_error["error"]["code"])
            self.assertEqual(cli_error["error"]["code"], "workspace_not_found")
            self.assertFalse((workspace / ".sapling" / "state.db").exists())

    def test_explain_cli_matches_api_error_for_run_not_resolved(self) -> None:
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

            code, cli_error = _run(["explain", routed["run_id"], "--workspace", str(workspace)])
            self.assertEqual(code, 1)

            api_error = handle_envelope(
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
            self.assertFalse(api_error["ok"])

            self.assertEqual(cli_error["error"]["code"], api_error["error"]["code"])
            self.assertEqual(cli_error["error"]["code"], "run_not_resolved")


if __name__ == "__main__":
    unittest.main()
