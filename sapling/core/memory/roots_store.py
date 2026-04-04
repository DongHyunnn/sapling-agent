from __future__ import annotations

from typing import Any

from sapling.storage.repositories import list_workspace_conventions


def get_roots_snapshot(conn: Any, workspace_id: str) -> dict[str, Any]:
    conventions = [dict(item) for item in list_workspace_conventions(conn, workspace_id)]
    return {
        "workspace_id": workspace_id,
        "workspace_conventions": conventions,
    }
