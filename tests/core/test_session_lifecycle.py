from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.sessions.lifecycle import load_session, resume_session, start_session


class SessionLifecycleTests(unittest.TestCase):
    def test_start_load_and_resume_session(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            started = start_session(workspace, "Lifecycle bootstrap")
            self.assertTrue(started["workspace_created"])

            loaded = load_session(workspace, started["session_id"])
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded["id"], started["session_id"])

            resumed = resume_session(workspace)
            self.assertIsNotNone(resumed)
            assert resumed is not None
            self.assertEqual(resumed["selected_session_id"], started["session_id"])
            self.assertLessEqual(len(resumed["recommended_next_steps"]), 3)

    def test_resume_session_does_not_create_missing_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "missing"
            workspace.mkdir()
            resumed = resume_session(workspace)
            self.assertIsNone(resumed)

    def test_reuse_active_does_not_create_new_bootstrap_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            first = start_session(workspace, "First title")
            second = start_session(workspace, "Second title", reuse_active=True)

            self.assertFalse(second["session_created"])
            self.assertEqual(second["session_id"], first["session_id"])
            self.assertEqual(second["task_id"], first["task_id"])
            self.assertEqual(second["snapshot_id"], first["snapshot_id"])

            resumed = resume_session(workspace)
            assert resumed is not None
            self.assertEqual(resumed["task_summary"], "First title")


if __name__ == "__main__":
    unittest.main()
