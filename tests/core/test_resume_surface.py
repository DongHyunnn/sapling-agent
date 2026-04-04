from __future__ import annotations

import unittest

from sapling.core.resume.surface import build_resume_surface


class ResumeSurfaceTests(unittest.TestCase):
    def test_resume_surface_truncates_to_active_budget(self) -> None:
        snapshot = {
            "snapshot_id": "snap_1",
            "workspace_id": "ws_1",
            "selected_session_id": "sess_1",
            "resume_reason": "reopen",
            "task_summary": "x" * 400,
            "recommended_next_steps": ["a", "b", "c", "d"],
            "open_questions": ["q1", "q2", "q3"],
            "last_active_files": ["f1", "f2", "f3", "f4"],
            "last_active_artifacts": ["a1", "a2", "a3"],
            "blockers": [],
            "snapshot_timestamp": "2026-04-01T00:00:00+00:00",
        }
        conventions = [{"key": "c1"}, {"key": "c2"}, {"key": "c3"}]
        surface = build_resume_surface(snapshot, workspace_conventions=conventions)

        self.assertEqual(len(surface["recommended_next_steps"]), 3)
        self.assertEqual(len(surface["open_questions"]), 2)
        self.assertEqual(len(surface["last_active_files"]), 3)
        self.assertEqual(len(surface["last_active_artifacts"]), 2)
        self.assertEqual(len(surface["workspace_conventions"]), 2)
        self.assertLessEqual(len(surface["task_summary"]), 280)


if __name__ == "__main__":
    unittest.main()
