from __future__ import annotations

import re
from typing import TypedDict


class RequestClassification(TypedDict):
    intent: str
    complexity: str
    requires_escalation: bool


class RequestScore(TypedDict):
    complexity_score: float
    risk_score: float


def _extract_explicit_target(task_summary: str) -> str | None:
    patterns = (
        r'append\s+[\s\S]+?\s+to\s+(?P<target>.+)',
        r'replace\s+[\s\S]+?\s+in\s+(?P<target>.+)',
        r'write\s+[\s\S]+?\s+to\s+(?P<target>.+)',
        r'delete\s+(?P<target>.+)',
        r'prepend\s+[\s\S]+?\s+to\s+(?P<target>.+)',
        r'replace\s+text\s+between\s+[\s\S]+?\s+and\s+[\s\S]+?\s+with\s+[\s\S]+?\s+in\s+(?P<target>.+)',
        r'insert\s+[\s\S]+?\s+before\s+[\s\S]+?\s+in\s+(?P<target>.+)',
        r'insert\s+[\s\S]+?\s+after\s+[\s\S]+?\s+in\s+(?P<target>.+)',
        r'replace\s+all\s+[\s\S]+?\s+in\s+(?P<target>.+)',
        r'copy\s+(?P<target>.+?)\s+to\s+[\s\S]+',
        r'move\s+(?P<target>.+?)\s+to\s+[\s\S]+',
        r'overwrite\s+(?P<target>.+?)\s+with\s+[\s\S]+',
    )
    for pattern in patterns:
        match = re.fullmatch(pattern, task_summary, re.IGNORECASE)
        if match is not None:
            return match.group("target").strip()
    return None


def _is_explicit_single_file_rename(task_summary: str) -> bool:
    match = re.fullmatch(
        r'rename\s+(?P<source>(?:\"[\s\S]*?\"|\'[\s\S]*?\'|.+?))\s+to\s+(?P<destination>(?:\"[\s\S]*\"|\'[\s\S]*\'|.+))',
        task_summary,
        re.IGNORECASE,
    )
    if match is None:
        return False

    def _looks_like_relative_path(value: str) -> bool:
        from pathlib import Path

        candidate = Path(value.strip())
        if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
            return False
        return candidate.suffix != ""

    def _normalize(raw_value: str) -> str:
        raw_value = raw_value.strip()
        if len(raw_value) >= 2 and raw_value[0] == raw_value[-1] and raw_value[0] in {'"', "'"}:
            return raw_value[1:-1]
        return raw_value

    raw_source = match.group("source").strip()
    raw_destination = match.group("destination").strip()
    source_quoted = len(raw_source) >= 2 and raw_source[0] == raw_source[-1] and raw_source[0] in {'"', "'"}
    destination_quoted = len(raw_destination) >= 2 and raw_destination[0] == raw_destination[-1] and raw_destination[0] in {'"', "'"}
    source = _normalize(raw_source)
    destination = _normalize(raw_destination)
    source_parts = re.split(r"\s+(?:and|or)\s+", source, maxsplit=1)
    destination_parts = re.split(r"\s+(?:and|or)\s+", destination, maxsplit=1)
    looks_like_file_ref = lambda value: re.fullmatch(r"[\w./-]+\.[a-z0-9]+", value.strip()) is not None
    if not source_quoted and len(source_parts) == 2 and all(looks_like_file_ref(part) for part in source_parts):
        return False
    if not destination_quoted and len(destination_parts) == 2 and all(looks_like_file_ref(part) for part in destination_parts):
        return False
    return _looks_like_relative_path(source) and _looks_like_relative_path(destination)


def _is_explicit_single_file_move(task_summary: str) -> bool:
    match = re.fullmatch(
        r'move\s+(?P<source>(?:\"[\s\S]*?\"|\'[\s\S]*?\'|.+?))\s+to\s+(?P<destination>(?:\"[\s\S]*\"|\'[\s\S]*\'|.+))',
        task_summary,
        re.IGNORECASE,
    )
    if match is None:
        return False

    def _looks_like_relative_path(value: str) -> bool:
        from pathlib import Path

        candidate = Path(value.strip())
        if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
            return False
        return candidate.suffix != ""

    def _normalize(raw_value: str) -> str:
        raw_value = raw_value.strip()
        if len(raw_value) >= 2 and raw_value[0] == raw_value[-1] and raw_value[0] in {'"', "'"}:
            return raw_value[1:-1]
        return raw_value

    raw_source = match.group("source").strip()
    raw_destination = match.group("destination").strip()
    source_quoted = len(raw_source) >= 2 and raw_source[0] == raw_source[-1] and raw_source[0] in {'"', "'"}
    destination_quoted = len(raw_destination) >= 2 and raw_destination[0] == raw_destination[-1] and raw_destination[0] in {'"', "'"}
    source = _normalize(raw_source)
    destination = _normalize(raw_destination)
    source_parts = re.split(r"\s+(?:and|or)\s+", source, maxsplit=1)
    destination_parts = re.split(r"\s+(?:and|or)\s+", destination, maxsplit=1)
    looks_like_file_ref = lambda value: re.fullmatch(r"[\w./-]+\.[a-z0-9]+", value.strip()) is not None
    if not source_quoted and len(source_parts) == 2 and all(looks_like_file_ref(part) for part in source_parts):
        return False
    if not destination_quoted and len(destination_parts) == 2 and all(looks_like_file_ref(part) for part in destination_parts):
        return False
    return _looks_like_relative_path(source) and _looks_like_relative_path(destination)


def _is_explicit_single_file_copy(task_summary: str) -> bool:
    match = re.fullmatch(
        r'copy\s+(?P<source>(?:\"[\s\S]*?\"|\'[\s\S]*?\'|.+?))\s+to\s+(?P<destination>(?:\"[\s\S]*\"|\'[\s\S]*\'|.+))',
        task_summary,
        re.IGNORECASE,
    )
    if match is None:
        return False

    def _looks_like_relative_path(value: str) -> bool:
        from pathlib import Path
        candidate = Path(value.strip())
        if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
            return False
        return candidate.suffix != ""

    def _normalize(raw_value: str) -> str:
        raw_value = raw_value.strip()
        if len(raw_value) >= 2 and raw_value[0] == raw_value[-1] and raw_value[0] in {'"', "'"}:
            return raw_value[1:-1]
        return raw_value

    raw_source = match.group("source").strip()
    raw_destination = match.group("destination").strip()
    source_quoted = len(raw_source) >= 2 and raw_source[0] == raw_source[-1] and raw_source[0] in {'"', "'"}
    destination_quoted = len(raw_destination) >= 2 and raw_destination[0] == raw_destination[-1] and raw_destination[0] in {'"', "'"}
    source = _normalize(raw_source)
    destination = _normalize(raw_destination)
    source_parts = re.split(r"\s+(?:and|or)\s+", source, maxsplit=1)
    destination_parts = re.split(r"\s+(?:and|or)\s+", destination, maxsplit=1)
    looks_like_file_ref = lambda value: re.fullmatch(r"[\w./-]+\.[a-z0-9]+", value.strip()) is not None
    if not source_quoted and len(source_parts) == 2 and all(looks_like_file_ref(part) for part in source_parts):
        return False
    if not destination_quoted and len(destination_parts) == 2 and all(looks_like_file_ref(part) for part in destination_parts):
        return False
    return _looks_like_relative_path(source) and _looks_like_relative_path(destination)


def _is_explicit_single_file_insert_after(task_summary: str) -> bool:
    match = re.fullmatch(
        r'insert\s+(?P<quote_insert>"[\s\S]*?"|\'[\s\S]*?\')\s+after\s+(?P<quote_anchor>"[\s\S]*?"|\'[\s\S]*?\')\s+in\s+(?P<target>.+)',
        task_summary,
        re.IGNORECASE,
    )
    if match is None:
        return False

    from pathlib import Path

    target = match.group("target").strip()
    if len(target) >= 2 and target[0] == target[-1] and target[0] in {'"', "'"}:
        target = target[1:-1]
    else:
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(re.fullmatch(r"[\w./-]+\.[a-z0-9]+", part) for part in parts):
                return False
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(re.fullmatch(r"[\w./-]+\.[a-z0-9]+", part) for part in parts):
                return False

    candidate = Path(target)
    if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
        return False
    return candidate.suffix != ""


def _is_explicit_single_file_insert_before(task_summary: str) -> bool:
    match = re.fullmatch(
        r'insert\s+(?P<quote_insert>"[\s\S]*?"|\'[\s\S]*?\')\s+before\s+(?P<quote_anchor>"[\s\S]*?"|\'[\s\S]*?\')\s+in\s+(?P<target>.+)',
        task_summary,
        re.IGNORECASE,
    )
    if match is None:
        return False

    from pathlib import Path

    target = match.group("target").strip()
    if len(target) >= 2 and target[0] == target[-1] and target[0] in {'"', "'"}:
        target = target[1:-1]
    else:
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(re.fullmatch(r"[\w./-]+\.[a-z0-9]+", part) for part in parts):
                return False
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(re.fullmatch(r"[\w./-]+\.[a-z0-9]+", part) for part in parts):
                return False

    candidate = Path(target)
    if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
        return False
    return candidate.suffix != ""


def _is_explicit_single_file_replace_all(task_summary: str) -> bool:
    match = re.fullmatch(
        r'replace\s+all\s+(?P<quote_old>"[\s\S]*?"|\'[\s\S]*?\')\s+with\s+(?P<quote_new>"[\s\S]*?"|\'[\s\S]*?\')\s+in\s+(?P<target>.+)',
        task_summary,
        re.IGNORECASE,
    )
    if match is None:
        return False

    from pathlib import Path

    target = match.group("target").strip()
    if len(target) >= 2 and target[0] == target[-1] and target[0] in {'"', "'"}:
        target = target[1:-1]
    else:
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(re.fullmatch(r"[\w./-]+\.[a-z0-9]+", part) for part in parts):
                return False
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(re.fullmatch(r"[\w./-]+\.[a-z0-9]+", part) for part in parts):
                return False

    candidate = Path(target)
    if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
        return False
    return candidate.suffix != ""


def _is_explicit_single_file_section_replace(task_summary: str) -> bool:
    match = re.fullmatch(
        r'replace\s+text\s+between\s+(?P<quote_start>"[\s\S]*?"|\'[\s\S]*?\')\s+and\s+(?P<quote_end>"[\s\S]*?"|\'[\s\S]*?\')\s+with\s+(?P<quote_repl>"[\s\S]*?"|\'[\s\S]*?\')\s+in\s+(?P<target>.+)',
        task_summary,
        re.IGNORECASE,
    )
    if match is None:
        return False

    from pathlib import Path

    target = match.group("target").strip()
    if len(target) >= 2 and target[0] == target[-1] and target[0] in {'"', "'"}:
        target = target[1:-1]
    else:
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(re.fullmatch(r"[\w./-]+\.[a-z0-9]+", part) for part in parts):
                return False
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(re.fullmatch(r"[\w./-]+\.[a-z0-9]+", part) for part in parts):
                return False

    candidate = Path(target)
    if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
        return False
    return candidate.suffix != ""


def _mentions_multiple_files(task_summary: str) -> bool:
    if _is_explicit_single_file_rename(task_summary):
        return False
    if _is_explicit_single_file_section_replace(task_summary):
        return False
    if _is_explicit_single_file_replace_all(task_summary):
        return False
    if _is_explicit_single_file_insert_before(task_summary):
        return False
    if _is_explicit_single_file_insert_after(task_summary):
        return False
    if _is_explicit_single_file_copy(task_summary):
        return False
    if _is_explicit_single_file_move(task_summary):
        return False
    target = _extract_explicit_target(task_summary)
    if target is not None:
        if len(target) >= 2 and target[0] == target[-1] and target[0] in {'"', "'"}:
            return False
        lower_target = target.lower()
        if " and " in lower_target or " or " in lower_target:
            path_parts = re.split(r"\s+(?:and|or)\s+", target, maxsplit=1)
            if len(path_parts) == 2:
                looks_like_file_ref = lambda value: re.fullmatch(r"[\w./-]+\.[a-z0-9]+", value.strip()) is not None
                if all(looks_like_file_ref(part) for part in path_parts):
                    return True
        return False
    file_refs = re.findall(r"\b[\w./-]+\.[a-z0-9]+\b", task_summary)
    if len(set(file_refs)) >= 2:
        return True
    return any(phrase in task_summary for phrase in ("multiple files", "several files", "across files"))


def classify_request(task_summary: str) -> RequestClassification:
    lowered = task_summary.lower()
    complex_markers = ("refactor", "architecture", "multi-file", "handoff", "escalat")
    if any(marker in lowered for marker in complex_markers) or _mentions_multiple_files(lowered):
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
