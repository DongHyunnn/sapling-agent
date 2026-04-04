from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.context.canopy_compiler import compile_canopy
from sapling.core.sessions.lifecycle import start_session
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import upsert_workspace_convention


class CanopyCompilerTests(unittest.TestCase):
    def test_compile_canopy_binds_resume_and_agents(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            (workspace / "AGENTS.md").write_text("workspace rules" * 100, encoding="utf-8")
            started = start_session(workspace, "Compile canopy")

            conn = open_db(default_db_path(workspace))
            apply_migrations(conn)
            upsert_workspace_convention(
                conn,
                started["workspace_id"],
                "explicit-fallback",
                "Use explicit fallback",
                "durable",
                0.95,
                3,
                "2026-04-01T00:00:00+00:00",
            )

            canopy = compile_canopy(workspace)
            self.assertEqual(canopy["workspace_root"], str(workspace.resolve()))
            self.assertEqual(len(canopy["agents_layers"]), 1)
            self.assertIsNotNone(canopy["resume_surface"])
            assert canopy["resume_surface"] is not None
            self.assertLessEqual(len(canopy["resume_surface"]["workspace_conventions"]), 2)
            self.assertLessEqual(len(canopy["agents_layers"][0]["content"]), 400)

    def test_compile_canopy_limits_agent_layer_count(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "AGENTS.md").write_text("root", encoding="utf-8")
            current = root
            for index in range(4):
                current = current / f"level_{index}"
                current.mkdir()
                (current / "AGENTS.md").write_text(f"layer-{index}", encoding="utf-8")

            canopy = compile_canopy(current)
            self.assertEqual(len(canopy["agents_layers"]), 3)


if __name__ == "__main__":
    unittest.main()
