from __future__ import annotations

from typing import TypedDict


class RequestClassification(TypedDict):
    intent: str
    complexity: str
    requires_escalation: bool


class RequestScore(TypedDict):
    complexity_score: float
    risk_score: float


def classify_request(task_summary: str) -> RequestClassification:
    lowered = task_summary.lower()
    complex_markers = ("refactor", "architecture", "multi-file", "handoff", "escalat")
    if any(marker in lowered for marker in complex_markers):
        return {"intent": "complex_change", "complexity": "high", "requires_escalation": True}
    if len(lowered.split()) <= 4:
        return {"intent": "small_change", "complexity": "low", "requires_escalation": False}
    return {"intent": "normal_change", "complexity": "medium", "requires_escalation": False}


def score_request(classification: RequestClassification, has_history: bool) -> RequestScore:
    if classification["requires_escalation"]:
        return {"complexity_score": 0.92, "risk_score": 0.88}
    if has_history:
        return {"complexity_score": 0.35, "risk_score": 0.25}
    return {"complexity_score": 0.2, "risk_score": 0.15}
