from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from sapling.cli import main


def _run(argv: list[str]) -> tuple[int, dict[str, object]]:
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


if __name__ == "__main__":
    unittest.main()
