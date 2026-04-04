from __future__ import annotations

import unittest

from sapling.config.loader import load_settings, load_static_rule_ids


class ConfigLoaderTests(unittest.TestCase):
    def test_load_static_rule_ids_is_deterministic(self) -> None:
        settings = load_settings()
        self.assertIn("routing", settings)
        self.assertEqual(load_static_rule_ids(), [])
        self.assertEqual(load_static_rule_ids(), [])


if __name__ == "__main__":
    unittest.main()
