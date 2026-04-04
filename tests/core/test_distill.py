from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.learning.distill import distill_outcome
from sapling.storage import apply_migrations, open_db
from sapling.storage.repositories import create_fallback_event, create_session, resolve_workspace, respond_fallback_event


class DistillTests(unittest.TestCase):
    def test_distill_outcome_requires_repeated_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace = base / "workspace"
            workspace.mkdir()
            conn = open_db(base / "state.db")
            apply_migrations(conn)
            workspace_record = resolve_workspace(conn, workspace)
            session = create_session(conn, workspace_record["id"])
            fallback = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], fallback["id"], "approve")

            result = distill_outcome(conn, workspace_record["id"])
            self.assertFalse(result["created"])

            fallback_two = create_fallback_event(conn, workspace_record["id"], session["id"], "host_capability_missing")
            respond_fallback_event(conn, workspace_record["id"], fallback_two["id"], "approve")
            result = distill_outcome(conn, workspace_record["id"])
            self.assertTrue(result["created"])


if __name__ == "__main__":
    unittest.main()
