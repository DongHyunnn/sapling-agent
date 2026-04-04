from __future__ import annotations

from pathlib import Path
from typing import Any, TypedDict

from sapling.core.context.agents_loader import load_agents_layers
from sapling.core.context.workspace_scanner import scan_workspace_context
from sapling.core.resume.surface import ResumeSurface
from sapling.core.resume.surface import build_resume_surface
from sapling.storage import apply_migrations, default_db_path, open_db
from sapling.storage.repositories import get_resume_snapshot, list_workspace_conventions, resolve_workspace

MAX_AGENTS_LAYERS = 3
MAX_AGENT_CHARS = 400


class Canopy(TypedDict):
    workspace_root: str
    agents_layers: list[dict[str, Any]]
    resume_surface: ResumeSurface | None
    workspace_context: dict[str, Any]


def compile_canopy(workspace_path: Path, session_id: str | None = None) -> Canopy:
    workspace_context = scan_workspace_context(workspace_path)
    agents_layers = load_agents_layers(workspace_path)[-MAX_AGENTS_LAYERS:]
    bounded_layers: list[dict[str, Any]] = []
    for layer in agents_layers:
        content = layer["content"]
        if len(content) > MAX_AGENT_CHARS:
            content = content[: MAX_AGENT_CHARS - 1] + "…"
        bounded_layers.append({**layer, "content": content})
    resume_surface: ResumeSurface | None = None

    db_path = default_db_path(workspace_path)
    if db_path.exists():
        conn = open_db(db_path)
        apply_migrations(conn)
        workspace = resolve_workspace(conn, workspace_path, create_if_missing=False)
        snapshot = get_resume_snapshot(conn, workspace["id"], session_id)
        if snapshot is not None:
            conventions = [dict(item) for item in list_workspace_conventions(conn, workspace["id"])]
            resume_surface = build_resume_surface(snapshot, workspace_conventions=conventions)

    return {
        "workspace_root": str(workspace_path.resolve()),
        "agents_layers": bounded_layers,
        "resume_surface": resume_surface,
        "workspace_context": dict(workspace_context),
    }
