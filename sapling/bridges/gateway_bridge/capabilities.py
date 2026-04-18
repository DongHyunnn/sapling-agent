from __future__ import annotations

from typing import TypedDict

from sapling.config.loader import load_settings


class ExtensionContributionRecord(TypedDict):
    contribution_id: str
    bridge_id: str
    kind: str
    name: str
    enabled: bool
    entry_ref: str | None
    allowed_tools: list[str]
    notes: str | None
    ownership_claims: list[str]


class BridgeCapabilityRecord(TypedDict):
    bridge_id: str
    host_family: str
    transport: str
    capability_kinds: list[str]
    host_brokered_execution: bool
    enabled: bool
    contributions: list[ExtensionContributionRecord]


def load_bridge_capabilities() -> dict[str, BridgeCapabilityRecord]:
    settings = load_settings()
    bridges = settings.get("bridges", {}).get("bridges", {})
    capabilities: dict[str, BridgeCapabilityRecord] = {}
    for bridge_id in ("pi", "omo"):
        config = bridges.get(bridge_id, {})
        contributions = []
        for index, contribution in enumerate(config.get("contributions", [])):
            contributions.append(
                {
                    "contribution_id": str(contribution.get("contribution_id", f"{bridge_id}-{index}")),
                    "bridge_id": bridge_id,
                    "kind": str(contribution.get("kind", "command")),
                    "name": str(contribution.get("name", f"{bridge_id}-contribution-{index}")),
                    "enabled": bool(contribution.get("enabled", True)),
                    "entry_ref": str(contribution["entry_ref"]) if contribution.get("entry_ref") is not None else None,
                    "allowed_tools": [str(tool) for tool in contribution.get("allowed_tools", [])],
                    "notes": str(contribution["notes"]) if contribution.get("notes") is not None else None,
                    "ownership_claims": [str(item) for item in contribution.get("ownership_claims", [])],
                }
            )
        capabilities[bridge_id] = {
            "bridge_id": bridge_id,
            "host_family": str(config.get("host_family", "opencode")),
            "transport": str(config.get("transport", "loopback-http")),
            "capability_kinds": [str(kind) for kind in config.get("capability_kinds", ["command", "hook", "agent", "skill", "mcp_server"])],
            "host_brokered_execution": bool(config.get("host_brokered_execution", True)),
            "enabled": bool(config.get("enabled", False)),
            "contributions": contributions,
        }
    return capabilities


def validate_bridge_capabilities(capabilities: dict[str, BridgeCapabilityRecord]) -> None:
    allowed_kinds = {"command", "hook", "agent", "skill", "mcp_server"}
    for capability in capabilities.values():
        if not capability["host_brokered_execution"]:
            raise ValueError("bridge_capability_mismatch")
        if any(kind not in allowed_kinds for kind in capability["capability_kinds"]):
            raise ValueError("bridge_capability_mismatch")
        if capability["bridge_id"] not in {"pi", "omo"}:
            raise ValueError("bridge_capability_mismatch")
        for contribution in capability["contributions"]:
            if contribution["kind"] not in allowed_kinds:
                raise ValueError("bridge_capability_mismatch")
            ownership_claims = contribution.get("ownership_claims")
            if not isinstance(ownership_claims, list):
                raise ValueError("bridge_capability_mismatch")
            if any(claim in {"memory", "routing", "growth", "writeback"} for claim in ownership_claims):
                raise ValueError("bridge_capability_mismatch")
