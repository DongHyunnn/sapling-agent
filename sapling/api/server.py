from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .handlers import handle_envelope
from .protocol import ProtocolError, build_error


class SidecarRequestHandler(BaseHTTPRequestHandler):
    workspace_root: Path | None = None

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/request":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        data = self.rfile.read(length)
        try:
            decoded = json.loads(data.decode("utf-8"))
            if not isinstance(decoded, dict):
                raise ProtocolError("invalid_request", "request body must be a JSON object")
            envelope = decoded
            response = handle_envelope(envelope, self.workspace_root)
        except json.JSONDecodeError:
            response = build_error(
                {"version": "v1", "request_id": None, "type": "unknown"},
                ProtocolError("invalid_request", "malformed JSON request body"),
                workspace_ref=None,
                session_id=None,
            )
        except ProtocolError as error:
            response = build_error(
                {"version": "v1", "request_id": None, "type": "unknown"},
                error,
                workspace_ref=None,
                session_id=None,
            )
        body = json.dumps(response, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        return


def serve(host: str = "127.0.0.1", port: int = 8765, workspace_root: Path | None = None) -> ThreadingHTTPServer:
    handler = type("ConfiguredSidecarRequestHandler", (SidecarRequestHandler,), {"workspace_root": workspace_root})
    server = ThreadingHTTPServer((host, port), handler)
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sapling.api.server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--workspace-root")
    args = parser.parse_args(argv)
    workspace_root = Path(args.workspace_root).resolve() if args.workspace_root else None
    server = serve(args.host, args.port, workspace_root)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
