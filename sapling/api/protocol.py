from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Mapping


class ProtocolError(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


SUPPORTED_REQUEST_TYPES = {
    "session.start",
    "resume.get",
    "doctor.get",
    "session.focus",
    "workspace.pin_primary",
    "checkpoint.create",
    "fallback.get",
    "decision.explain",
    "fallback.respond",
    "candidates.list",
    "candidates.review",
}


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def validate_envelope(envelope: Mapping[str, Any]) -> None:
    required = ["version", "request_id", "timestamp", "type", "payload"]
    missing = [field for field in required if field not in envelope]
    if missing:
        raise ProtocolError("invalid_request", f"missing required envelope fields: {', '.join(missing)}")
    if not isinstance(envelope.get("payload"), Mapping):
        raise ProtocolError("invalid_request", "payload must be an object")
    if envelope.get("type") not in SUPPORTED_REQUEST_TYPES:
        raise ProtocolError("unsupported_request_type", f"unsupported request type: {envelope.get('type')}")


def build_success(
    request: Mapping[str, Any],
    payload: Mapping[str, Any],
    *,
    workspace_ref: Mapping[str, Any] | None,
    session_id: str | None,
) -> dict[str, Any]:
    return {
        "version": request["version"],
        "request_id": request["request_id"],
        "timestamp": utc_now(),
        "workspace_ref": dict(workspace_ref) if workspace_ref is not None else None,
        "session_id": session_id,
        "type": f"{request['type']}.result",
        "ok": True,
        "payload": dict(payload),
    }


def build_error(
    request: Mapping[str, Any],
    error: ProtocolError,
    *,
    workspace_ref: Mapping[str, Any] | None,
    session_id: str | None,
) -> dict[str, Any]:
    return {
        "version": request.get("version", "v1"),
        "request_id": request.get("request_id"),
        "timestamp": utc_now(),
        "workspace_ref": dict(workspace_ref) if workspace_ref is not None else None,
        "session_id": session_id,
        "type": f"{request.get('type', 'unknown')}.error",
        "ok": False,
        "error": {
            "code": error.code,
            "message": error.message,
            "retryable": error.retryable,
        },
    }
