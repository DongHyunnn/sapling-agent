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


class CliSmokeTests(unittest.TestCase):
    def test_start_resume_and_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            code, start = _run(["start", "--workspace", str(workspace), "--title", "Bootstrap Sapling workspace"])
            self.assertEqual(code, 0)
            self.assertTrue(start["workspace_created"])
            self.assertTrue(start["session_created"])

            code, resumed = _run(["resume", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["selected_session_id"], start["session_id"])
            self.assertEqual(resumed["task_summary"], "Bootstrap Sapling workspace")
            self.assertEqual(resumed["snapshot_id"], start["snapshot_id"])

            code, doctor = _run(["doctor", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertTrue(doctor["ok"])
            self.assertEqual(doctor["db_status"], "ok")
            self.assertEqual(doctor["migration_status"], "ok")

    def test_focus_pin_and_checkpoint_flow(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()

            code, first = _run(["start", "--workspace", str(workspace), "--title", "First session"])
            self.assertEqual(code, 0)

            code, second = _run(["start", "--workspace", str(workspace), "--title", "Second session"])
            self.assertEqual(code, 0)

            first_session_id = str(first["session_id"])
            second_session_id = str(second["session_id"])

            code, focused = _run(["focus", "--workspace", str(workspace), "--session-id", first_session_id])
            self.assertEqual(code, 0)
            self.assertTrue(focused["focused"])

            code, resumed = _run(["resume", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["selected_session_id"], first_session_id)

            code, pinned = _run(["pin-primary", "--workspace", str(workspace), "--session-id", second_session_id, "--action", "set"])
            self.assertEqual(code, 0)
            self.assertTrue(pinned["pinned"])

            code, resumed = _run(["resume", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["selected_session_id"], second_session_id)

            code, unpinned = _run(["pin-primary", "--workspace", str(workspace), "--action", "clear"])
            self.assertEqual(code, 0)
            self.assertFalse(unpinned["pinned"])

            code, checkpoint = _run(["checkpoint", "--workspace", str(workspace), "--session-id", first_session_id, "--reason", "manual"])
            self.assertEqual(code, 0)
            self.assertTrue(str(checkpoint["checkpoint_id"]).startswith("chk_"))

            code, resumed = _run(["resume", "--workspace", str(workspace)])
            self.assertEqual(code, 0)
            self.assertEqual(resumed["selected_session_id"], second_session_id)


if __name__ == "__main__":
    unittest.main()
