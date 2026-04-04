from __future__ import annotations

from typing import Any


def propose_rule(trigger: dict[str, Any], decision: dict[str, Any], *, evidence_count: int) -> dict[str, Any]:
    return {
        "id": "rule_candidate_001",
        "scope": "workspace",
        "state": "probation",
        "trigger": trigger,
        "decision": decision,
        "confidence": 0.65,
        "evidence_count": evidence_count,
        "source_sessions": [],
    }


def propose_skill(title: str, occurrence_count: int) -> dict[str, Any]:
    return {
        "title": title,
        "status": "candidate",
        "confidence": 0.65,
        "occurrence_count": occurrence_count,
    }
