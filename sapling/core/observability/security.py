from __future__ import annotations

from pathlib import Path


DISALLOWED_SHELL_PATTERNS = ("rm -rf /", "sudo ", "mkfs", "dd if=")


def validate_shell_command(command: str) -> None:
    lowered = command.lower()
    if any(pattern in lowered for pattern in DISALLOWED_SHELL_PATTERNS):
        raise ValueError("shell_execution_blocked")


def validate_artifact_path(base_path: Path, artifact_path: Path) -> None:
    try:
        artifact_path.resolve().relative_to(base_path.resolve())
    except ValueError as exc:
        raise ValueError("artifact_path_invalid") from exc
