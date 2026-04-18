from __future__ import annotations

from typing import Any


SUCCESSFUL_PI_RULE_ID = "learned:successful-pi-execution"
SUCCESSFUL_PI_CONVENTION_KEY = "successful-pi-execution"
SUCCESSFUL_PI_TITLE = "Repeated successful Pi execution"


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


def propose_successful_pi_outcome_learning(*, evidence_count: int) -> dict[str, Any]:
    confidence = 0.65 if evidence_count < 3 else 0.75
    convention_status = "candidate" if confidence >= 0.60 else "observed"
    return {
        "rule_id": SUCCESSFUL_PI_RULE_ID,
        "convention_key": SUCCESSFUL_PI_CONVENTION_KEY,
        "convention_statement": "Recent lightweight Pi tasks have succeeded consistently in this workspace.",
        "convention_status": convention_status,
        "confidence": confidence,
        "candidate": {
            "title": SUCCESSFUL_PI_TITLE,
            "status": "candidate",
            "confidence": confidence,
            "occurrence_count": evidence_count,
            "summary": "Pattern distilled from repeated successful lightweight Pi executions.",
        },
    }
