from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.context.workspace_scanner import scan_workspace_context


class WorkspaceScannerTests(unittest.TestCase):
    def test_scan_workspace_context(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "README.md").write_text("readme", encoding="utf-8")
            (root / "MASTER_SPEC.md").write_text("spec", encoding="utf-8")
            (root / "AGENTS.md").write_text("agents", encoding="utf-8")

            scanned = scan_workspace_context(root)

            self.assertEqual(scanned["workspace_root"], str(root.resolve()))
            assert scanned["readme_path"] is not None
            self.assertTrue(scanned["readme_path"].endswith("README.md"))
            self.assertEqual(len(scanned["agents_paths"]), 1)


if __name__ == "__main__":
    unittest.main()
