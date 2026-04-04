from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_settings() -> dict[str, Any]:
    config_dir = repo_root() / "configs"
    settings: dict[str, Any] = {}

    for path in sorted(config_dir.glob("*.yaml")):
        with path.open("r", encoding="utf-8") as handle:
            settings[path.stem] = yaml.safe_load(handle) or {}

    return settings


def load_static_rule_ids() -> list[str]:
    settings = load_settings()
    routing = settings.get("routing", {})
    routing_config = routing.get("routing", {})
    static_rules = routing_config.get("static_rules", [])
    return sorted(str(rule_id) for rule_id in static_rules)
