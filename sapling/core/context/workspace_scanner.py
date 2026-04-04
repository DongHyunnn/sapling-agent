from __future__ import annotations

from pathlib import Path
from typing import TypedDict


class WorkspaceContext(TypedDict):
    workspace_root: str
    readme_path: str | None
    master_spec_path: str | None
    agents_paths: list[str]


def scan_workspace_context(workspace_path: Path) -> WorkspaceContext:
    resolved = workspace_path.resolve()
    readme = resolved / "README.md"
    master_spec = resolved / "MASTER_SPEC.md"
    agents_paths = [str(path) for path in sorted(resolved.rglob("AGENTS.md")) if ".git" not in path.parts]
    return {
        "workspace_root": str(resolved),
        "readme_path": str(readme) if readme.exists() else None,
        "master_spec_path": str(master_spec) if master_spec.exists() else None,
        "agents_paths": agents_paths,
    }
