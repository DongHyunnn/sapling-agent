from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sapling.core.context.agents_loader import discover_agents_documents, load_agents_layers


class AgentsLoaderTests(unittest.TestCase):
    def test_discover_and_load_agents_layers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "AGENTS.md").write_text("root", encoding="utf-8")
            nested = root / "nested"
            nested.mkdir()
            (nested / "AGENTS.md").write_text("nested", encoding="utf-8")

            discovered = discover_agents_documents(nested)
            layers = load_agents_layers(nested)

            self.assertEqual(len(discovered), 2)
            self.assertEqual([layer["content"] for layer in layers], ["root", "nested"])


if __name__ == "__main__":
    unittest.main()
