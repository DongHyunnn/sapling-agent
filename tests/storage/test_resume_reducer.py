from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.repositories.workspaces import WorkspaceRecord

from sapling.storage.db import open_db
from sapling.storage.migrate import apply_migrations
from sapling.storage.repositories import (
    create_checkpoint,
    create_session,
    create_task,
    focus_session,
    get_resume_snapshot,
    pin_primary_session,
    resolve_workspace,
    write_resume_snapshot,
)


class ResumeReducerTests(unittest.TestCase):
    temp_dir: tempfile.TemporaryDirectory[str] | None = None
    base: Path = Path()
    workspace_path: Path = Path()
    workspace_id: str = ""
    conn = None

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.temp_dir.name)
        self.workspace_path = self.base / "workspace"
        self.workspace_path.mkdir()
        self.conn = open_db(self.base / "state.db")
        apply_migrations(self.conn)
        workspace: WorkspaceRecord = resolve_workspace(self.conn, self.workspace_path)
        self.workspace_id = workspace["id"]

    def tearDown(self) -> None:
        assert self.temp_dir is not None
        self.temp_dir.cleanup()

    def _seed_session(self, name: str, snapshot_timestamp_suffix: str) -> dict[str, str]:
        assert self.conn is not None
        session = create_session(self.conn, self.workspace_id)
        task = create_task(self.conn, self.workspace_id, session["id"], name)
        write_resume_snapshot(
            self.conn,
            workspace_id=self.workspace_id,
            session_id=session["id"],
            resume_reason="manual_resume",
            task_summary=name,
            recommended_next_steps=[f"step-{snapshot_timestamp_suffix}"],
        )
        return {"session_id": session["id"], "task_id": task["id"]}

    def test_focus_wins_over_newer_snapshot(self) -> None:
        first = self._seed_session("first", "1")
        second = self._seed_session("second", "2")
        assert self.conn is not None
        focus_session(self.conn, self.workspace_id, first["session_id"], "2026-03-31T10:00:00+00:00")

        loaded = get_resume_snapshot(self.conn, self.workspace_id)
        assert loaded is not None
        self.assertEqual(loaded["selected_session_id"], first["session_id"])

    def test_primary_pin_wins_over_focus(self) -> None:
        first = self._seed_session("first", "1")
        second = self._seed_session("second", "2")
        assert self.conn is not None
        focus_session(self.conn, self.workspace_id, second["session_id"], "2026-03-31T10:00:00+00:00")
        pin_primary_session(self.conn, self.workspace_id, first["session_id"], "set", "2026-03-31T11:00:00+00:00")

        loaded = get_resume_snapshot(self.conn, self.workspace_id)
        assert loaded is not None
        self.assertEqual(loaded["selected_session_id"], first["session_id"])

    def test_checkpoint_wins_when_no_focus_or_pin(self) -> None:
        first = self._seed_session("first", "1")
        second = self._seed_session("second", "2")
        assert self.conn is not None
        create_checkpoint(self.conn, self.workspace_id, first["session_id"], "manual", "keep first")

        loaded = get_resume_snapshot(self.conn, self.workspace_id)
        assert loaded is not None
        self.assertEqual(loaded["selected_session_id"], first["session_id"])

    def test_checkpoint_requires_existing_snapshot(self) -> None:
        assert self.conn is not None
        session = create_session(self.conn, self.workspace_id)
        with self.assertRaisesRegex(ValueError, "session_not_active"):
            create_checkpoint(self.conn, self.workspace_id, session["id"], "manual")

    def test_last_heartbeat_wins_when_no_other_signals_exist(self) -> None:
        first = self._seed_session("first", "1")
        second = self._seed_session("second", "2")
        assert self.conn is not None
        self.conn.execute(
            "UPDATE sessions SET last_heartbeat_at = ? WHERE id = ?",
            ("2026-03-31T10:00:00+00:00", first["session_id"]),
        )
        self.conn.execute(
            "UPDATE sessions SET last_heartbeat_at = ? WHERE id = ?",
            ("2026-03-31T11:00:00+00:00", second["session_id"]),
        )
        self.conn.commit()

        loaded = get_resume_snapshot(self.conn, self.workspace_id)
        assert loaded is not None
        self.assertEqual(loaded["selected_session_id"], second["session_id"])

    def test_session_id_breaks_ties_deterministically(self) -> None:
        first = self._seed_session("first", "1")
        second = self._seed_session("second", "2")
        assert self.conn is not None
        for session_id in (first["session_id"], second["session_id"]):
            self.conn.execute(
                "UPDATE sessions SET last_heartbeat_at = ?, last_focused_at = NULL WHERE id = ?",
                ("2026-03-31T10:00:00+00:00", session_id),
            )
        self.conn.commit()

        loaded = get_resume_snapshot(self.conn, self.workspace_id)
        assert loaded is not None
        self.assertEqual(loaded["selected_session_id"], min(first["session_id"], second["session_id"]))

    def test_workspace_isolation_is_preserved(self) -> None:
        assert self.conn is not None
        first = self._seed_session("first", "1")
        other_workspace_path = self.base / "workspace-two"
        other_workspace_path.mkdir()
        other_workspace = resolve_workspace(self.conn, other_workspace_path)
        other_session = create_session(self.conn, other_workspace["id"])
        create_task(self.conn, other_workspace["id"], other_session["id"], "other")
        write_resume_snapshot(
            self.conn,
            workspace_id=other_workspace["id"],
            session_id=other_session["id"],
            resume_reason="manual_resume",
            task_summary="other",
            recommended_next_steps=["other-step"],
        )
        pin_primary_session(self.conn, other_workspace["id"], other_session["id"], "set")

        loaded = get_resume_snapshot(self.conn, self.workspace_id)
        assert loaded is not None
        self.assertEqual(loaded["selected_session_id"], first["session_id"])

    def test_focus_signal_survives_reopen(self) -> None:
        first = self._seed_session("first", "1")
        second = self._seed_session("second", "2")
        assert self.conn is not None
        focus_session(self.conn, self.workspace_id, first["session_id"], "2026-03-31T10:00:00+00:00")
        self.conn.close()

        reopened = open_db(self.base / "state.db")
        try:
            loaded = get_resume_snapshot(reopened, self.workspace_id)
            assert loaded is not None
            self.assertEqual(loaded["selected_session_id"], first["session_id"])
        finally:
            reopened.close()
