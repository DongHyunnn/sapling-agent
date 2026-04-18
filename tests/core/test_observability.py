from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.observability import validate_artifact_path, validate_shell_command
from sapling.core.observability.health_report import build_health_report
from sapling.core.observability.nightly import sample_nightly_maintenance_flow
from sapling.core.sessions.lifecycle import start_session


class ObservabilityTests(unittest.TestCase):
    def test_build_health_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            start_session(workspace, "Bootstrap")
            report = build_health_report(workspace)
            self.assertEqual(report["db_status"], "ok")
            self.assertEqual(report["sqlite_hardening"]["journal_mode"], "wal")
            self.assertTrue(report["sqlite_hardening"]["foreign_keys"])
            self.assertTrue(report["sqlite_hardening"]["busy_timeout_configured"])
            self.assertEqual(report["sqlite_hardening"]["integrity_check"], "ok")
            self.assertEqual(report["sqlite_hardening"]["foreign_key_violations"], 0)
            self.assertTrue(report["sqlite_hardening"]["ok"])
            self.assertIn("runtime_handoff", report["supported_replay_fixture_types"])

    def test_sample_nightly_maintenance_flow(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            start_session(workspace, "Bootstrap")
            result = sample_nightly_maintenance_flow(workspace)
            self.assertTrue(result["completed"])
            self.assertIn("health_report", result)

    def test_security_guards(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            validate_shell_command("python -m unittest")
            validate_artifact_path(workspace, workspace / "artifact.json")
            with self.assertRaisesRegex(ValueError, "shell_execution_blocked"):
                validate_shell_command("sudo rm -rf /")
            with self.assertRaisesRegex(ValueError, "artifact_path_invalid"):
                validate_artifact_path(workspace, workspace.parent / "outside.txt")


if __name__ == "__main__":
    unittest.main()
