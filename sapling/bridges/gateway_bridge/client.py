from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping
from urllib import request


class SidecarClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8765") -> None:
        self.base_url = base_url.rstrip("/")

    def call(self, envelope: Mapping[str, Any]) -> dict[str, Any]:
        payload = json.dumps(dict(envelope), ensure_ascii=False).encode("utf-8")
        req = request.Request(
            f"{self.base_url}/request",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with request.urlopen(req) as response:  # noqa: S310 - local loopback by design
            return json.loads(response.read().decode("utf-8"))


def default_workspace_ref(path: str | Path) -> dict[str, str]:
    return {"path_alias": str(Path(path).resolve())}
