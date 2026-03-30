from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.storage.db import open_db
from sapling.storage.migrate import apply_migrations


class MigrationTests(unittest.TestCase):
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

            self.assertEqual(count, 2)
            self.assertIn("workspaces", tables)
            self.assertIn("sessions", tables)
            self.assertIn("tasks", tables)
            self.assertIn("resume_snapshots", tables)


if __name__ == "__main__":
    unittest.main()
