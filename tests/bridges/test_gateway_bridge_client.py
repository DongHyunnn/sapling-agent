from __future__ import annotations

import tempfile
import threading
import time
import unittest
from pathlib import Path

from sapling.api.server import serve
from sapling.bridges.gateway_bridge.client import SidecarClient, default_workspace_ref


class GatewayBridgeClientTests(unittest.TestCase):
    def test_client_calls_contract_surface(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            server = serve(port=8767, workspace_root=workspace)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            time.sleep(0.05)
            client = SidecarClient("http://127.0.0.1:8767")
            try:
                started = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_start",
                        "timestamp": "2026-03-31T00:00:00+00:00",
                        "type": "session.start",
                        "payload": {"workspace_ref": default_workspace_ref(workspace)},
                    }
                )
                self.assertTrue(started["ok"])

                response = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_doctor",
                        "timestamp": "2026-03-31T00:00:01+00:00",
                        "type": "doctor.get",
                        "workspace_ref": default_workspace_ref(workspace),
                        "payload": {},
                    }
                )
                self.assertTrue(response["ok"])
                self.assertEqual(response["type"], "doctor.get.result")
                self.assertIn("db_status", response["payload"])

                missing_doctor = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_missing_doctor",
                        "timestamp": "2026-03-31T00:00:02+00:00",
                        "type": "doctor.get",
                        "workspace_ref": {"path_alias": str(workspace / 'missing')},
                        "payload": {},
                    }
                )
                self.assertFalse(missing_doctor["ok"])
                self.assertEqual(missing_doctor["error"]["code"], "doctor_not_available")

                missing_workspace = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_missing_focus",
                        "timestamp": "2026-03-31T00:00:03+00:00",
                        "type": "session.focus",
                        "workspace_ref": {"path_alias": str(workspace / 'missing')},
                        "payload": {"workspace_id": "ws_missing", "session_id": "sess_missing", "focused_at": "2026-03-31T00:00:01+00:00"},
                    }
                )
                self.assertFalse(missing_workspace["ok"])
                self.assertEqual(missing_workspace["error"]["code"], "workspace_not_found")

                missing_focus_payload = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_missing_focus_payload",
                        "timestamp": "2026-03-31T00:00:03+00:00",
                        "type": "session.focus",
                        "workspace_ref": default_workspace_ref(workspace),
                        "payload": {"focused_at": "2026-03-31T00:00:03+00:00"},
                    }
                )
                self.assertFalse(missing_focus_payload["ok"])
                self.assertEqual(missing_focus_payload["error"]["code"], "session_not_found")

                payload_focus_wins = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_payload_focus_wins",
                        "timestamp": "2026-03-31T00:00:03+00:00",
                        "type": "session.focus",
                        "workspace_ref": {"path_alias": str(workspace), "workspace_id": "ws_stale"},
                        "payload": {
                            "workspace_id": started["payload"]["workspace_ref"]["workspace_id"],
                            "session_id": started["payload"]["session_id"],
                            "focused_at": "2026-03-31T00:00:03+00:00",
                        },
                    }
                )
                self.assertTrue(payload_focus_wins["ok"])

                missing_pin_workspace = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_missing_pin_workspace",
                        "timestamp": "2026-03-31T00:00:04+00:00",
                        "type": "workspace.pin_primary",
                        "workspace_ref": default_workspace_ref(workspace),
                        "payload": {"session_id": started["payload"]["session_id"], "action": "set"},
                    }
                )
                self.assertFalse(missing_pin_workspace["ok"])
                self.assertEqual(missing_pin_workspace["error"]["code"], "workspace_not_found")

                payload_pin_wins = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_payload_pin_wins",
                        "timestamp": "2026-03-31T00:00:04+00:00",
                        "type": "workspace.pin_primary",
                        "workspace_ref": {"path_alias": str(workspace), "workspace_id": "ws_stale"},
                        "payload": {
                            "workspace_id": started["payload"]["workspace_ref"]["workspace_id"],
                            "session_id": started["payload"]["session_id"],
                            "action": "set",
                        },
                    }
                )
                self.assertTrue(payload_pin_wins["ok"])

                wrong_checkpoint = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_wrong_checkpoint",
                        "timestamp": "2026-03-31T00:00:05+00:00",
                        "type": "checkpoint.create",
                        "workspace_ref": {"path_alias": str(workspace), "workspace_id": "ws_wrong"},
                        "session_id": started["payload"]["session_id"],
                        "payload": {"reason": "manual"},
                    }
                )
                self.assertFalse(wrong_checkpoint["ok"])
                self.assertEqual(wrong_checkpoint["error"]["code"], "checkpoint_not_allowed")
            finally:
                server.shutdown()
                thread.join(timeout=1)
                server.server_close()


if __name__ == "__main__":
    unittest.main()
