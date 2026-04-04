from __future__ import annotations

from pathlib import Path
from typing import TypedDict


class AgentsLayer(TypedDict):
    path: str
    content: str
    depth: int


def discover_agents_documents(workspace_path: Path) -> list[Path]:
    resolved = workspace_path.resolve()
    candidates: list[Path] = []
    for candidate in [resolved, *resolved.parents]:
        agents_path = candidate / "AGENTS.md"
        if agents_path.exists():
            candidates.append(agents_path)
    return sorted(set(candidates), key=lambda item: len(item.parts))


def load_agents_layers(workspace_path: Path) -> list[AgentsLayer]:
    layers: list[AgentsLayer] = []
    for agents_path in discover_agents_documents(workspace_path):
        layers.append(
            {
                "path": str(agents_path),
                "content": agents_path.read_text(encoding="utf-8"),
                "depth": len(agents_path.resolve().parts),
            }
        )
    return layers
