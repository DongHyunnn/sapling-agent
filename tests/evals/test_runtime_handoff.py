from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.orchestration.grove_handoff import build_runtime_handoff, validate_runtime_handoff
from sapling.core.policy.router import route_task
from sapling.core.sessions.lifecycle import start_session


class RuntimeHandoffTests(unittest.TestCase):
    def test_build_and_validate_runtime_handoff(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            started = start_session(workspace, "Bootstrap")
            routed = route_task(workspace, started["session_id"], "multi-file architecture refactor")
            handoff = build_runtime_handoff(workspace, routed["decision_id"])
            validate_runtime_handoff(handoff)
            self.assertEqual(handoff["decision_id"], routed["decision_id"])


if __name__ == "__main__":
    unittest.main()
