from __future__ import annotations

import unittest

from sapling.bridges.gateway_bridge.capabilities import load_bridge_capabilities, validate_bridge_capabilities


class BridgeCapabilityTests(unittest.TestCase):
    def test_load_bridge_capabilities(self) -> None:
        capabilities = load_bridge_capabilities()
        self.assertIn("pi", capabilities)
        self.assertIn("omo", capabilities)
        self.assertTrue(capabilities["pi"]["enabled"])
        self.assertFalse(capabilities["omo"]["enabled"])
        self.assertEqual(capabilities["pi"]["contributions"], [])

    def test_validate_bridge_capabilities_rejects_bad_shape(self) -> None:
        with self.assertRaisesRegex(ValueError, "bridge_capability_mismatch"):
            validate_bridge_capabilities(
                {
                    "bad": {
                        "bridge_id": "bad",
                        "host_family": "opencode",
                        "transport": "loopback-http",
                        "capability_kinds": ["invalid"],
                        "host_brokered_execution": False,
                        "enabled": True,
                        "contributions": [],
                    }
                }
            )

    def test_validate_bridge_capabilities_rejects_ownership_claims(self) -> None:
        with self.assertRaisesRegex(ValueError, "bridge_capability_mismatch"):
            validate_bridge_capabilities(
                {
                    "pi": {
                        "bridge_id": "pi",
                        "host_family": "opencode",
                        "transport": "loopback-http",
                        "capability_kinds": ["command"],
                        "host_brokered_execution": True,
                        "enabled": True,
                        "contributions": [
                            {
                                "contribution_id": "bad",
                                "bridge_id": "pi",
                                "kind": "command",
                                "name": "bad",
                                "enabled": True,
                                "entry_ref": None,
                                "allowed_tools": [],
                                "notes": None,
                                "ownership_claims": ["memory"],
                            }
                        ],
                    }
                }
            )


if __name__ == "__main__":
    unittest.main()
