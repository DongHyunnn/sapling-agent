from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.db import SQLITE_BUSY_TIMEOUT_MS, open_db
from sapling.storage.migrate import apply_migrations


class MigrationTests(unittest.TestCase):
    def test_open_db_applies_sqlite_hardening_pragmas(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "state.db"
            conn = open_db(db_path)

            journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
            busy_timeout_ms = conn.execute("PRAGMA busy_timeout").fetchone()[0]
            foreign_keys = conn.execute("PRAGMA foreign_keys").fetchone()[0]

            self.assertEqual(str(journal_mode).lower(), "wal")
            self.assertEqual(int(busy_timeout_ms), SQLITE_BUSY_TIMEOUT_MS)
            self.assertEqual(int(foreign_keys), 1)

    def test_apply_migrations_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "state.db"
            conn = open_db(db_path)

            apply_migrations(conn)
            apply_migrations(conn)

            count = conn.execute("SELECT COUNT(*) AS count FROM schema_migrations").fetchone()["count"]
            tables = {
                row["name"]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
            }

            self.assertEqual(count, 4)
            self.assertIn("workspaces", tables)
            self.assertIn("sessions", tables)
            self.assertIn("tasks", tables)
            self.assertIn("resume_snapshots", tables)
            self.assertIn("fallback_events", tables)

    def test_upgrade_existing_0001_database_to_latest(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "state.db"
            conn = open_db(db_path)

            initial_sql = (Path(__file__).resolve().parents[2] / "migrations" / "0001_bootstrap.sql").read_text(encoding="utf-8")
            conn.executescript(initial_sql)
            conn.execute(
                "INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                ("0001_bootstrap", "2026-03-30T00:00:00+00:00"),
            )
            conn.commit()

            apply_migrations(conn)

            count = conn.execute("SELECT COUNT(*) AS count FROM schema_migrations").fetchone()["count"]
            session_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(sessions)").fetchall()
            }
            workspace_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(workspaces)").fetchall()
            }

            runtime_run_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(runtime_runs)").fetchall()
            }
            routing_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(routing_decisions)").fetchall()
            }

            self.assertEqual(count, 4)
            self.assertIn("last_focused_at", session_columns)
            self.assertIn("primary_session_id", workspace_columns)
            self.assertIn("primary_pinned_at", workspace_columns)
            self.assertIn("completed_at", runtime_run_columns)
            self.assertIn("changed_files", runtime_run_columns)
            self.assertIn("matched_rule_ids", routing_columns)


if __name__ == "__main__":
    unittest.main()
