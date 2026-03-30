from __future__ import annotations

import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from sapling.api.server import serve
from sapling.bridges.gateway_bridge.client import SidecarClient, default_workspace_ref


class SidecarHttpTests(unittest.TestCase):
    def test_http_roundtrip_for_session_start_and_resume(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            server = serve(port=8766, workspace_root=workspace)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            time.sleep(0.05)
            client = SidecarClient("http://127.0.0.1:8766")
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
                session_id = started["payload"]["session_id"]
                resumed = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_resume",
                        "timestamp": "2026-03-31T00:00:01+00:00",
                        "type": "resume.get",
                        "workspace_ref": default_workspace_ref(workspace),
                        "payload": {"resume_reason": "reopen", "session_id": session_id},
                    }
                )
                self.assertTrue(resumed["ok"])
                self.assertEqual(resumed["payload"]["selected_session_id"], session_id)
                self.assertNotIn("selected_session_id", resumed["payload"]["snapshot"])

                reused = client.call(
                    {
                        "version": "v1",
                        "request_id": "req_reuse",
                        "timestamp": "2026-03-31T00:00:02+00:00",
                        "type": "session.start",
                        "payload": {
                            "workspace_ref": default_workspace_ref(workspace),
                            "session_attach": "reuse_active",
                        },
                    }
                )
                self.assertTrue(reused["ok"])
                self.assertEqual(reused["payload"]["session_id"], session_id)
            finally:
                server.shutdown()
                thread.join(timeout=1)
                server.server_close()

    def test_http_invalid_json_returns_contract_error(self) -> None:
        import urllib.request

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            server = serve(port=8768, workspace_root=workspace)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            time.sleep(0.05)
            try:
                request = urllib.request.Request(
                    "http://127.0.0.1:8768/request",
                    data=b"{bad json",
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(request) as response:  # noqa: S310 - local loopback by design
                    payload = json.loads(response.read().decode("utf-8"))
                self.assertFalse(payload["ok"])
                self.assertEqual(payload["error"]["code"], "invalid_request")
            finally:
                server.shutdown()
                thread.join(timeout=1)
                server.server_close()


if __name__ == "__main__":
    unittest.main()
