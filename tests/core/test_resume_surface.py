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
        surface = build_resume_surface(
            snapshot,
            workspace_conventions=conventions,
            latest_pi_execution={
                "run_id": "run_1",
                "status": "succeeded",
                "outcome_summary": "host-brokered pi execution completed task: " + ("y" * 400),
            },
        )

        self.assertEqual(len(surface["recommended_next_steps"]), 3)
        self.assertEqual(len(surface["open_questions"]), 2)
        self.assertEqual(len(surface["last_active_files"]), 3)
        self.assertEqual(len(surface["last_active_artifacts"]), 2)
        self.assertEqual(len(surface["workspace_conventions"]), 2)
        self.assertFalse(surface["blocked_on_user"])
        self.assertLessEqual(len(surface["task_summary"]), 280)
        latest_pi_execution = surface["latest_pi_execution"]
        self.assertIsNotNone(latest_pi_execution)
        assert latest_pi_execution is not None
        self.assertEqual(latest_pi_execution["run_id"], "run_1")
        self.assertEqual(latest_pi_execution["status"], "succeeded")
        self.assertLessEqual(len(latest_pi_execution["outcome_summary"] or ""), 280)

    def test_resume_surface_marks_blocked_on_user_from_snapshot_reason(self) -> None:
        surface = build_resume_surface(
            {
                "snapshot_id": "snap_2",
                "workspace_id": "ws_1",
                "selected_session_id": "sess_1",
                "resume_reason": "blocked_on_user",
                "task_summary": "fix typo",
                "recommended_next_steps": ["clarify"],
                "open_questions": ["Which file?", "What exact edit?", "Anything else?"],
                "last_active_files": [],
                "last_active_artifacts": ["run_1"],
                "blockers": ["Waiting for user clarification before Pi execution starts"],
                "snapshot_timestamp": "2026-04-01T00:00:00+00:00",
            }
        )

        self.assertTrue(surface["blocked_on_user"])
        self.assertEqual(surface["open_questions"], ["Which file?", "What exact edit?"])


if __name__ == "__main__":
    unittest.main()
