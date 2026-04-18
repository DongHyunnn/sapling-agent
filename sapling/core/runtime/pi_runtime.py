from __future__ import annotations

import re
import sqlite3
from importlib import import_module
from pathlib import Path
from typing import TypedDict

from ...storage import apply_migrations, default_db_path, open_db
from ...storage.repositories import complete_runtime_run, get_runtime_run


class PiRuntimeResult(TypedDict):
    run_id: str
    status: str
    outcome_summary: str
    host_brokered_execution: bool


class SingleFileAppendPlan(TypedDict):
    relative_path: str
    appended_text: str


class SingleFileReplacePlan(TypedDict):
    relative_path: str
    old_text: str
    new_text: str


class SingleFileWritePlan(TypedDict):
    relative_path: str
    file_text: str


class SingleFileOverwritePlan(TypedDict):
    relative_path: str
    file_text: str


class SingleFileDeletePlan(TypedDict):
    relative_path: str


class SingleFileRenamePlan(TypedDict):
    source_relative_path: str
    destination_relative_path: str


class SingleFileMovePlan(TypedDict):
    source_relative_path: str
    destination_relative_path: str


class SingleFileCopyPlan(TypedDict):
    source_relative_path: str
    destination_relative_path: str


class SingleFileInsertAfterPlan(TypedDict):
    relative_path: str
    anchor_text: str
    inserted_text: str


class SingleFileInsertBeforePlan(TypedDict):
    relative_path: str
    anchor_text: str
    inserted_text: str


class SingleFileReplaceAllPlan(TypedDict):
    relative_path: str
    old_text: str
    new_text: str


class SingleFilePrependPlan(TypedDict):
    relative_path: str
    prepended_text: str


class SingleFileSectionReplacePlan(TypedDict):
    relative_path: str
    start_anchor: str
    end_anchor: str
    replacement_text: str


def _looks_like_relative_file_reference(value: str) -> bool:
    candidate = Path(value.strip())
    if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
        return False
    return candidate.suffix != ""


def _is_plain_single_ref(value: str) -> bool:
    stripped = value.strip()
    return "/" not in stripped and "\\" not in stripped and _looks_like_relative_file_reference(stripped)


def _is_explicit_second_file_ref(left: str, right: str) -> bool:
    left_path = Path(left.strip())
    right_path = Path(right.strip())
    return _looks_like_relative_file_reference(left.strip()) and right_path.suffix != ""


def _infer_task_action(task_title: str) -> str:
    normalized = task_title.lower()
    for action in ("fix", "rename", "update", "add", "remove", "refactor", "document", "append"):
        if action in normalized.split():
            return action
    return "handle"


def _infer_task_focus(task_title: str, action: str) -> str:
    stop_words = {"the", "a", "an", "for", "to", "and", "of", "in", "on", "with"}
    focus_words = [word for word in task_title.lower().split() if word not in stop_words and word != action]
    if not focus_words:
        return task_title.lower()
    return " ".join(focus_words[:4])


def _build_task_coupled_lines(task_title: str) -> list[str]:
    action = _infer_task_action(task_title)
    focus = _infer_task_focus(task_title, action)
    return [
        f"Requested outcome: {task_title}",
        "Planned Pi handling:",
        f"- primary action: {action}",
        f"- focus area: {focus}",
        "- execution lane: produce one focused workspace artifact for this routed Pi task.",
    ]


def _validate_pi_capability(pi_capability: dict[str, object]) -> dict[str, object]:
    allowed_kinds = {"command", "hook", "agent", "skill", "mcp_server"}
    if pi_capability.get("bridge_id") != "pi":
        raise ValueError("bridge_capability_mismatch")
    if pi_capability.get("host_brokered_execution") is not True:
        raise ValueError("bridge_capability_mismatch")
    capability_kinds = pi_capability.get("capability_kinds")
    if not isinstance(capability_kinds, list) or any(kind not in allowed_kinds for kind in capability_kinds):
        raise ValueError("bridge_capability_mismatch")
    contributions = pi_capability.get("contributions")
    if not isinstance(contributions, list):
        raise ValueError("bridge_capability_mismatch")
    for contribution in contributions:
        if not isinstance(contribution, dict):
            raise ValueError("bridge_capability_mismatch")
        if contribution.get("kind") not in allowed_kinds:
            raise ValueError("bridge_capability_mismatch")
        ownership_claims = contribution.get("ownership_claims")
        if not isinstance(ownership_claims, list):
            raise ValueError("bridge_capability_mismatch")
        if any(claim in {"memory", "routing", "growth", "writeback"} for claim in ownership_claims):
            raise ValueError("bridge_capability_mismatch")
    return pi_capability


def normalize_pi_result(run_id: str, status: str, outcome_summary: str) -> PiRuntimeResult:
    return {
        "run_id": run_id,
        "status": status,
        "outcome_summary": outcome_summary,
        "host_brokered_execution": True,
    }


def _complete_failed_run(conn: sqlite3.Connection, run_id: str, outcome_summary: str) -> None:
    complete_runtime_run(conn, run_id, "failed", outcome_summary=outcome_summary, changed_files=[])


def _parse_single_file_append_task(task_title: str) -> SingleFileAppendPlan:
    match = re.fullmatch(r"append\s+(['\"])(?P<text>[\s\S]*?)\1\s+to\s+(?P<target>.+)", task_title.strip(), re.IGNORECASE)
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    target = match.group("target").strip()
    lower_target = target.lower()
    if " or " in lower_target:
        raise ValueError("pi_target_path_ambiguous")
    if " and " in lower_target:
        raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "appended_text": match.group("text"),
    }


def _parse_single_file_replace_task(task_title: str) -> SingleFileReplacePlan:
    match = re.fullmatch(
        r"replace\s+(?P<quote_old>['\"])(?P<old>[\s\S]*?)(?P=quote_old)\s+with\s+"
        r"(?P<quote_new>['\"])(?P<new>[\s\S]*?)(?P=quote_new)\s+in\s+(?P<target>.+)",
        task_title.strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    raw_target = match.group("target").strip()
    if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
        target = raw_target[1:-1]
    else:
        target = raw_target
        lower_target = target.lower()
        if " or " in lower_target:
            ambiguous_parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(ambiguous_parts) == 2 and all(_looks_like_relative_file_reference(part) for part in ambiguous_parts):
                raise ValueError("pi_target_path_ambiguous")
        if " and " in lower_target:
            multi_parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(multi_parts) == 2 and all(_looks_like_relative_file_reference(part) for part in multi_parts):
                raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "old_text": match.group("old"),
        "new_text": match.group("new"),
    }


def _parse_single_file_write_task(task_title: str) -> SingleFileWritePlan:
    match = re.fullmatch(r"write\s+(?P<quote>['\"])(?P<text>[\s\S]*?)(?P=quote)\s+to\s+(?P<target>.+)", task_title.strip(), re.IGNORECASE)
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    target = match.group("target").strip()
    if len(target) >= 2 and target[0] == target[-1] and target[0] in {'"', "'"}:
        target = target[1:-1]
    lower_target = target.lower()
    if " or " in lower_target:
        ambiguous_parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
        if len(ambiguous_parts) == 2 and all(_is_plain_single_ref(part) for part in ambiguous_parts):
            raise ValueError("pi_target_path_ambiguous")
    if " and " in lower_target:
        multi_parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
        if len(multi_parts) == 2 and all(_is_plain_single_ref(part) for part in multi_parts):
            raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "file_text": match.group("text"),
    }


def _parse_single_file_overwrite_task(task_title: str) -> SingleFileOverwritePlan:
    match = re.fullmatch(r"overwrite\s+(?P<target>.+)\s+with\s+(?P<quote>['\"])(?P<text>[\s\S]*?)(?P=quote)", task_title.strip(), re.IGNORECASE)
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    raw_target = match.group("target").strip()
    if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
        target = raw_target[1:-1]
    else:
        target = raw_target
        lower_target = target.lower()
        if " or " in lower_target:
            ambiguous_parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(ambiguous_parts) == 2 and all(_looks_like_relative_file_reference(part) for part in ambiguous_parts):
                raise ValueError("pi_target_path_ambiguous")
        if " and " in lower_target:
            multi_parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(multi_parts) == 2 and all(_looks_like_relative_file_reference(part) for part in multi_parts):
                raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "file_text": match.group("text"),
    }


def _parse_single_file_delete_task(task_title: str) -> SingleFileDeletePlan:
    match = re.fullmatch(r"delete\s+(?P<target>.+)", task_title.strip(), re.IGNORECASE)
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    raw_target = match.group("target").strip()
    if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
        target = raw_target[1:-1]
    else:
        target = raw_target
        lower_target = target.lower()
        if " or " in lower_target:
            ambiguous_parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(ambiguous_parts) == 2 and all(_looks_like_relative_file_reference(part) for part in ambiguous_parts):
                raise ValueError("pi_target_path_ambiguous")
        if " and " in lower_target:
            multi_parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(multi_parts) == 2 and all(_looks_like_relative_file_reference(part) for part in multi_parts):
                raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {"relative_path": relative_path.as_posix()}


def _parse_single_file_rename_task(task_title: str) -> SingleFileRenamePlan:
    match = re.fullmatch(
        r"rename\s+(?P<source>(?:\"[\s\S]*?\"|'[\s\S]*?'|.+?))\s+to\s+(?P<destination>(?:\"[\s\S]*\"|'[\s\S]*'|.+))",
        task_title.strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    def _normalize_target(raw_target: str, ambiguous_code: str, multi_code: str) -> str:
        raw_target = raw_target.strip()
        if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
            return raw_target[1:-1]
        lower_target = raw_target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", raw_target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError(ambiguous_code)
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", raw_target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError(multi_code)
        return raw_target

    source_target = _normalize_target(match.group("source"), "pi_source_path_ambiguous", "pi_multi_file_not_supported")
    destination_target = _normalize_target(match.group("destination"), "pi_destination_path_ambiguous", "pi_multi_file_not_supported")

    source_path = Path(source_target)
    destination_path = Path(destination_target)
    for path_value in (source_path, destination_path):
        if path_value.is_absolute() or any(part in {"", ".", ".."} for part in path_value.parts):
            raise ValueError("pi_task_shape_unsupported")

    return {
        "source_relative_path": source_path.as_posix(),
        "destination_relative_path": destination_path.as_posix(),
    }


def _parse_single_file_move_task(task_title: str) -> SingleFileMovePlan:
    match = re.fullmatch(
        r"move\s+(?P<source>(?:\"[\s\S]*?\"|'[\s\S]*?'|.+?))\s+to\s+(?P<destination>(?:\"[\s\S]*\"|'[\s\S]*'|.+))",
        task_title.strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    def _normalize_target(raw_target: str, ambiguous_code: str, multi_code: str) -> str:
        raw_target = raw_target.strip()
        if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
            return raw_target[1:-1]
        lower_target = raw_target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", raw_target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError(ambiguous_code)
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", raw_target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError(multi_code)
        return raw_target

    source_target = _normalize_target(match.group("source"), "pi_source_path_ambiguous", "pi_multi_file_not_supported")
    destination_target = _normalize_target(match.group("destination"), "pi_destination_path_ambiguous", "pi_multi_file_not_supported")

    source_path = Path(source_target)
    destination_path = Path(destination_target)
    for path_value in (source_path, destination_path):
        if path_value.is_absolute() or any(part in {"", ".", ".."} for part in path_value.parts):
            raise ValueError("pi_task_shape_unsupported")

    return {
        "source_relative_path": source_path.as_posix(),
        "destination_relative_path": destination_path.as_posix(),
    }


def _parse_single_file_copy_task(task_title: str) -> SingleFileCopyPlan:
    match = re.fullmatch(
        r"copy\s+(?P<source>(?:\"[\s\S]*?\"|'[\s\S]*?'|.+?))\s+to\s+(?P<destination>(?:\"[\s\S]*\"|'[\s\S]*'|.+))",
        task_title.strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    def _normalize_target(raw_target: str, ambiguous_code: str, multi_code: str) -> str:
        raw_target = raw_target.strip()
        if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
            return raw_target[1:-1]
        lower_target = raw_target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", raw_target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError(ambiguous_code)
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", raw_target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError(multi_code)
        return raw_target

    source_target = _normalize_target(match.group("source"), "pi_source_path_ambiguous", "pi_multi_file_not_supported")
    destination_target = _normalize_target(match.group("destination"), "pi_destination_path_ambiguous", "pi_multi_file_not_supported")
    source_path = Path(source_target)
    destination_path = Path(destination_target)
    for path_value in (source_path, destination_path):
        if path_value.is_absolute() or any(part in {"", ".", ".."} for part in path_value.parts):
            raise ValueError("pi_task_shape_unsupported")
    return {
        "source_relative_path": source_path.as_posix(),
        "destination_relative_path": destination_path.as_posix(),
    }


def _parse_single_file_insert_after_task(task_title: str) -> SingleFileInsertAfterPlan:
    match = re.fullmatch(
        r"insert\s+(?P<quote_insert>['\"])(?P<insert>[\s\S]*?)(?P=quote_insert)\s+after\s+"
        r"(?P<quote_anchor>['\"])(?P<anchor>[\s\S]*?)(?P=quote_anchor)\s+in\s+(?P<target>.+)",
        task_title.strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    raw_target = match.group("target").strip()
    if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
        target = raw_target[1:-1]
    else:
        target = raw_target
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_target_path_ambiguous")
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "anchor_text": match.group("anchor"),
        "inserted_text": match.group("insert"),
    }


def _parse_single_file_insert_before_task(task_title: str) -> SingleFileInsertBeforePlan:
    match = re.fullmatch(
        r"insert\s+(?P<quote_insert>['\"])(?P<insert>[\s\S]*?)(?P=quote_insert)\s+before\s+"
        r"(?P<quote_anchor>['\"])(?P<anchor>[\s\S]*?)(?P=quote_anchor)\s+in\s+(?P<target>.+)",
        task_title.strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    raw_target = match.group("target").strip()
    if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
        target = raw_target[1:-1]
    else:
        target = raw_target
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_target_path_ambiguous")
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "anchor_text": match.group("anchor"),
        "inserted_text": match.group("insert"),
    }


def _parse_single_file_replace_all_task(task_title: str) -> SingleFileReplaceAllPlan:
    match = re.fullmatch(
        r"replace\s+all\s+(?P<quote_old>['\"])(?P<old>[\s\S]*?)(?P=quote_old)\s+with\s+"
        r"(?P<quote_new>['\"])(?P<new>[\s\S]*?)(?P=quote_new)\s+in\s+(?P<target>.+)",
        task_title.strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    raw_target = match.group("target").strip()
    if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
        target = raw_target[1:-1]
    else:
        target = raw_target
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_target_path_ambiguous")
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "old_text": match.group("old"),
        "new_text": match.group("new"),
    }


def _parse_single_file_prepend_task(task_title: str) -> SingleFilePrependPlan:
    match = re.fullmatch(r"prepend\s+(['\"])(?P<text>[\s\S]*?)\1\s+to\s+(?P<target>.+)", task_title.strip(), re.IGNORECASE)
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    raw_target = match.group("target").strip()
    if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
        target = raw_target[1:-1]
    else:
        target = raw_target
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_target_path_ambiguous")
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "prepended_text": match.group("text"),
    }


def _parse_single_file_section_replace_task(task_title: str) -> SingleFileSectionReplacePlan:
    match = re.fullmatch(
        r"replace\s+text\s+between\s+(?P<quote_start>['\"])(?P<start>[\s\S]*?)(?P=quote_start)\s+and\s+"
        r"(?P<quote_end>['\"])(?P<end>[\s\S]*?)(?P=quote_end)\s+with\s+"
        r"(?P<quote_repl>['\"])(?P<replacement>[\s\S]*?)(?P=quote_repl)\s+in\s+(?P<target>.+)",
        task_title.strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("pi_task_shape_unsupported")

    raw_target = match.group("target").strip()
    if len(raw_target) >= 2 and raw_target[0] == raw_target[-1] and raw_target[0] in {'"', "'"}:
        target = raw_target[1:-1]
    else:
        target = raw_target
        lower_target = target.lower()
        if " or " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+or\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_target_path_ambiguous")
        if " and " in lower_target:
            parts = [part.strip() for part in re.split(r"\s+and\s+", target, maxsplit=1)]
            if len(parts) == 2 and all(_looks_like_relative_file_reference(part) for part in parts):
                raise ValueError("pi_multi_file_not_supported")

    relative_path = Path(target)
    if relative_path.is_absolute() or any(part in {"", ".", ".."} for part in relative_path.parts):
        raise ValueError("pi_task_shape_unsupported")

    return {
        "relative_path": relative_path.as_posix(),
        "start_anchor": match.group("start"),
        "end_anchor": match.group("end"),
        "replacement_text": match.group("replacement"),
    }


def _append_text_to_workspace_file(workspace_path: Path, plan: SingleFileAppendPlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_task_shape_unsupported") from error

    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    if not resolved_target_path.is_file():
        raise ValueError("pi_task_shape_unsupported")

    try:
        existing_text = target_path.read_text(encoding="utf-8")
        next_text = existing_text if existing_text.endswith("\n") or existing_text == "" else f"{existing_text}\n"
        next_text = f"{next_text}{plan['appended_text']}\n"
        target_path.write_text(next_text, encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ValueError("pi_execution_failed") from error

    return target_path


def _replace_text_in_workspace_file(workspace_path: Path, plan: SingleFileReplacePlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_task_shape_unsupported") from error

    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    if not resolved_target_path.is_file():
        raise ValueError("pi_task_shape_unsupported")

    try:
        existing_text = target_path.read_text(encoding="utf-8")
        match_count = existing_text.count(plan["old_text"])
        if match_count == 0:
            raise ValueError("pi_replace_text_not_found")
        if match_count > 1:
            raise ValueError("pi_replace_text_not_unique")
        next_text = existing_text.replace(plan["old_text"], plan["new_text"], 1)
        target_path.write_text(next_text, encoding="utf-8")
    except ValueError:
        raise
    except (OSError, UnicodeDecodeError) as error:
        raise ValueError("pi_execution_failed") from error

    return target_path


def _write_new_workspace_file(workspace_path: Path, plan: SingleFileWritePlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()

    if target_path.exists():
        raise ValueError("pi_target_already_exists")

    parent_path = target_path.parent
    try:
        resolved_parent_path = parent_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_parent_directory_missing") from error

    try:
        resolved_parent_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    try:
        target_path.write_text(plan["file_text"], encoding="utf-8")
    except OSError as error:
        raise ValueError("pi_execution_failed") from error

    return target_path


def _overwrite_workspace_file(workspace_path: Path, plan: SingleFileOverwritePlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_target_not_found") from error

    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    if not resolved_target_path.is_file():
        raise ValueError("pi_target_not_file")

    try:
        _ = target_path.read_text(encoding="utf-8")
        target_path.write_text(plan["file_text"], encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ValueError("pi_execution_failed") from error

    return target_path


def _delete_workspace_file(workspace_path: Path, plan: SingleFileDeletePlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_target_not_found") from error

    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    if not resolved_target_path.exists():
        raise ValueError("pi_target_not_found")
    if not resolved_target_path.is_file():
        raise ValueError("pi_target_not_file")

    try:
        target_path.unlink()
    except OSError as error:
        raise ValueError("pi_execution_failed") from error

    return target_path


def _rename_workspace_file(workspace_path: Path, plan: SingleFileRenamePlan) -> tuple[Path, Path]:
    source_path = workspace_path / Path(plan["source_relative_path"])
    destination_path = workspace_path / Path(plan["destination_relative_path"])
    resolved_workspace_path = workspace_path.resolve()

    try:
        resolved_source_path = source_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_source_not_found") from error

    try:
        resolved_source_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    if not resolved_source_path.is_file():
        raise ValueError("pi_source_not_file")

    try:
        resolved_destination_parent = destination_path.parent.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_destination_parent_missing") from error

    try:
        resolved_destination_parent.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    if destination_path.exists() or destination_path.is_symlink():
        raise ValueError("pi_destination_already_exists")
    if source_path.parent != destination_path.parent:
        raise ValueError("pi_rename_cross_directory_not_supported")

    try:
        source_path.rename(destination_path)
    except OSError as error:
        raise ValueError("pi_execution_failed") from error

    return source_path, destination_path


def _move_workspace_file(workspace_path: Path, plan: SingleFileMovePlan) -> tuple[Path, Path]:
    source_path = workspace_path / Path(plan["source_relative_path"])
    destination_path = workspace_path / Path(plan["destination_relative_path"])
    resolved_workspace_path = workspace_path.resolve()

    try:
        resolved_source_path = source_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_source_not_found") from error

    try:
        resolved_source_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    if not resolved_source_path.is_file():
        raise ValueError("pi_source_not_file")

    try:
        resolved_destination_parent = destination_path.parent.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_destination_parent_missing") from error

    try:
        resolved_destination_parent.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error

    if destination_path.exists() or destination_path.is_symlink():
        raise ValueError("pi_destination_already_exists")

    try:
        source_path.rename(destination_path)
    except OSError as error:
        raise ValueError("pi_execution_failed") from error

    return source_path, destination_path


def _copy_workspace_file(workspace_path: Path, plan: SingleFileCopyPlan) -> tuple[Path, Path]:
    source_path = workspace_path / Path(plan["source_relative_path"])
    destination_path = workspace_path / Path(plan["destination_relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_source_path = source_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_source_not_found") from error
    try:
        resolved_source_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error
    if not resolved_source_path.is_file():
        raise ValueError("pi_source_not_file")
    try:
        resolved_destination_parent = destination_path.parent.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_destination_parent_missing") from error
    try:
        resolved_destination_parent.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error
    if destination_path.exists() or destination_path.is_symlink():
        raise ValueError("pi_destination_already_exists")
    try:
        source_text = source_path.read_text(encoding="utf-8")
        destination_path.write_text(source_text, encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ValueError("pi_execution_failed") from error
    return source_path, destination_path


def _insert_after_in_workspace_file(workspace_path: Path, plan: SingleFileInsertAfterPlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_target_not_found") from error
    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error
    if not resolved_target_path.is_file():
        raise ValueError("pi_target_not_file")
    try:
        existing_text = target_path.read_text(encoding="utf-8")
        match_count = existing_text.count(plan["anchor_text"])
        if match_count == 0:
            raise ValueError("pi_anchor_text_not_found")
        if match_count > 1:
            raise ValueError("pi_anchor_text_not_unique")
        next_text = existing_text.replace(plan["anchor_text"], f"{plan['anchor_text']}{plan['inserted_text']}", 1)
        target_path.write_text(next_text, encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("pi_execution_failed") from error
    except ValueError:
        raise
    except OSError as error:
        raise ValueError("pi_execution_failed") from error
    return target_path


def _insert_before_in_workspace_file(workspace_path: Path, plan: SingleFileInsertBeforePlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_target_not_found") from error
    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error
    if not resolved_target_path.is_file():
        raise ValueError("pi_target_not_file")
    try:
        existing_text = target_path.read_text(encoding="utf-8")
        match_count = existing_text.count(plan["anchor_text"])
        if match_count == 0:
            raise ValueError("pi_anchor_text_not_found")
        if match_count > 1:
            raise ValueError("pi_anchor_text_not_unique")
        next_text = existing_text.replace(plan["anchor_text"], f"{plan['inserted_text']}{plan['anchor_text']}", 1)
        target_path.write_text(next_text, encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("pi_execution_failed") from error
    except ValueError:
        raise
    except OSError as error:
        raise ValueError("pi_execution_failed") from error
    return target_path


def _replace_all_in_workspace_file(workspace_path: Path, plan: SingleFileReplaceAllPlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_target_not_found") from error
    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error
    if not resolved_target_path.is_file():
        raise ValueError("pi_target_not_file")
    try:
        if plan["old_text"] == "":
            raise ValueError("pi_replace_text_empty")
        existing_text = target_path.read_text(encoding="utf-8")
        match_count = existing_text.count(plan["old_text"])
        if match_count == 0:
            raise ValueError("pi_replace_text_not_found")
        next_text = existing_text.replace(plan["old_text"], plan["new_text"])
        target_path.write_text(next_text, encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("pi_execution_failed") from error
    except ValueError:
        raise
    except OSError as error:
        raise ValueError("pi_execution_failed") from error
    return target_path


def _prepend_text_to_workspace_file(workspace_path: Path, plan: SingleFilePrependPlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_target_not_found") from error
    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error
    if not resolved_target_path.is_file():
        raise ValueError("pi_target_not_file")
    try:
        existing_text = target_path.read_text(encoding="utf-8")
        target_path.write_text(f"{plan['prepended_text']}{existing_text}", encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("pi_execution_failed") from error
    except OSError as error:
        raise ValueError("pi_execution_failed") from error
    return target_path


def _replace_section_in_workspace_file(workspace_path: Path, plan: SingleFileSectionReplacePlan) -> Path:
    target_path = workspace_path / Path(plan["relative_path"])
    resolved_workspace_path = workspace_path.resolve()
    try:
        resolved_target_path = target_path.resolve(strict=True)
    except OSError as error:
        raise ValueError("pi_target_not_found") from error
    try:
        resolved_target_path.relative_to(resolved_workspace_path)
    except ValueError as error:
        raise ValueError("pi_target_path_outside_workspace") from error
    if not resolved_target_path.is_file():
        raise ValueError("pi_target_not_file")
    try:
        existing_text = target_path.read_text(encoding="utf-8")
        start_count = existing_text.count(plan["start_anchor"])
        end_count = existing_text.count(plan["end_anchor"])
        if start_count == 0:
            raise ValueError("pi_start_anchor_not_found")
        if end_count == 0:
            raise ValueError("pi_end_anchor_not_found")
        if start_count > 1:
            raise ValueError("pi_start_anchor_not_unique")
        if end_count > 1:
            raise ValueError("pi_end_anchor_not_unique")
        start_index = existing_text.index(plan["start_anchor"])
        end_index = existing_text.index(plan["end_anchor"])
        replacement_start = start_index + len(plan["start_anchor"])
        if replacement_start > end_index:
            raise ValueError("pi_anchor_order_invalid")
        next_text = f"{existing_text[:replacement_start]}{plan['replacement_text']}{existing_text[end_index:]}"
        target_path.write_text(next_text, encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("pi_execution_failed") from error
    except ValueError:
        raise
    except OSError as error:
        raise ValueError("pi_execution_failed") from error
    return target_path


def _write_pi_execution_artifact(workspace_path: Path, run_id: str, bridge_id: str, task_title: str) -> Path:
    artifact_dir = workspace_path / ".sapling" / "pi-executions"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifact_dir / f"{run_id}.md"
    artifact_path.write_text(
        "\n".join(
            [
                f"# Pi execution {run_id}",
                "",
                f"Bridge: {bridge_id}",
                f"Task: {task_title}",
                "",
                *_build_task_coupled_lines(task_title),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return artifact_path


def _execute_pi_task_for_title(workspace_path: Path, task_title: str) -> tuple[Path, list[str]]:
    def _run_append() -> tuple[Path, list[str]]:
        plan = _parse_single_file_append_task(task_title)
        target_path = _append_text_to_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_replace() -> tuple[Path, list[str]]:
        plan = _parse_single_file_replace_task(task_title)
        target_path = _replace_text_in_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_write() -> tuple[Path, list[str]]:
        plan = _parse_single_file_write_task(task_title)
        target_path = _write_new_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_overwrite() -> tuple[Path, list[str]]:
        plan = _parse_single_file_overwrite_task(task_title)
        target_path = _overwrite_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_delete() -> tuple[Path, list[str]]:
        plan = _parse_single_file_delete_task(task_title)
        target_path = _delete_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_rename() -> tuple[Path, list[str]]:
        plan = _parse_single_file_rename_task(task_title)
        source_path, destination_path = _rename_workspace_file(workspace_path, plan)
        return destination_path, [destination_path.relative_to(workspace_path).as_posix(), source_path.relative_to(workspace_path).as_posix()]

    def _run_move() -> tuple[Path, list[str]]:
        plan = _parse_single_file_move_task(task_title)
        source_path, destination_path = _move_workspace_file(workspace_path, plan)
        return destination_path, [destination_path.relative_to(workspace_path).as_posix(), source_path.relative_to(workspace_path).as_posix()]

    def _run_copy() -> tuple[Path, list[str]]:
        plan = _parse_single_file_copy_task(task_title)
        _source_path, destination_path = _copy_workspace_file(workspace_path, plan)
        return destination_path, [destination_path.relative_to(workspace_path).as_posix()]

    def _run_insert_after() -> tuple[Path, list[str]]:
        plan = _parse_single_file_insert_after_task(task_title)
        target_path = _insert_after_in_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_insert_before() -> tuple[Path, list[str]]:
        plan = _parse_single_file_insert_before_task(task_title)
        target_path = _insert_before_in_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_replace_all() -> tuple[Path, list[str]]:
        plan = _parse_single_file_replace_all_task(task_title)
        target_path = _replace_all_in_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_prepend() -> tuple[Path, list[str]]:
        plan = _parse_single_file_prepend_task(task_title)
        target_path = _prepend_text_to_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    def _run_section_replace() -> tuple[Path, list[str]]:
        plan = _parse_single_file_section_replace_task(task_title)
        target_path = _replace_section_in_workspace_file(workspace_path, plan)
        return target_path, [target_path.relative_to(workspace_path).as_posix()]

    execution_attempts = (
        _run_append,
        _run_replace,
        _run_write,
        _run_overwrite,
        _run_delete,
        _run_rename,
        _run_move,
        _run_copy,
        _run_insert_after,
        _run_insert_before,
        _run_replace_all,
        _run_prepend,
        _run_section_replace,
    )

    last_error: ValueError | None = None
    for attempt in execution_attempts:
        try:
            return attempt()
        except ValueError as error:
            if str(error) != "pi_task_shape_unsupported":
                raise
            last_error = error
    raise last_error or ValueError("pi_task_shape_unsupported")


def requires_pi_clarification(task_title: str) -> bool:
    parse_attempts = (
        _parse_single_file_append_task,
        _parse_single_file_replace_task,
        _parse_single_file_write_task,
        _parse_single_file_overwrite_task,
        _parse_single_file_delete_task,
        _parse_single_file_rename_task,
        _parse_single_file_move_task,
        _parse_single_file_copy_task,
        _parse_single_file_insert_after_task,
        _parse_single_file_insert_before_task,
        _parse_single_file_replace_all_task,
        _parse_single_file_prepend_task,
        _parse_single_file_section_replace_task,
    )
    for attempt in parse_attempts:
        try:
            _ = attempt(task_title)
            return False
        except ValueError as error:
            if str(error) in {"pi_task_shape_unsupported", "pi_target_path_ambiguous"}:
                continue
            return False
    return True


def run_pi_task(workspace_path: Path, run_id: str) -> PiRuntimeResult:
    conn = open_db(default_db_path(workspace_path))
    apply_migrations(conn)
    run = get_runtime_run(conn, run_id)
    if run is None:
        raise ValueError("run_not_found")
    try:
        capabilities_module = import_module("sapling.bridges.gateway_bridge.capabilities")
        capabilities = capabilities_module.load_bridge_capabilities()
        pi_capability = _validate_pi_capability(capabilities["pi"])
        if not pi_capability["enabled"]:
            raise ValueError("bridge_capability_mismatch")
        if run["selected_runtime"] != "pi" or run["selected_mode"] not in {"seed", "sapling"}:
            raise ValueError("bridge_capability_mismatch")

        task = conn.execute("SELECT title FROM tasks WHERE id = ?", (run["task_id"],)).fetchone()
        if task is None:
            raise ValueError("task_not_found")

        try:
            bridge_id = str(pi_capability["bridge_id"])
            artifact_path = _write_pi_execution_artifact(workspace_path, run_id, bridge_id, task["title"])
            target_path, changed_files = _execute_pi_task_for_title(workspace_path, task["title"])
        except OSError as error:
            raise ValueError("pi_execution_failed") from error

        task_lines = _build_task_coupled_lines(task["title"])
        outcome_summary = (
            f"host-brokered pi execution wrote {artifact_path.relative_to(workspace_path)} and edited "
            f"{target_path.relative_to(workspace_path)} for task '{task['title']}' via {bridge_id} "
            f"({task_lines[2][2:]}; {task_lines[3][2:]})"
        )
        completed = complete_runtime_run(
            conn,
            run_id,
            "succeeded",
            outcome_summary=outcome_summary,
            changed_files=changed_files,
        )
    except ValueError as error:
        _complete_failed_run(conn, run_id, str(error))
        raise
    return normalize_pi_result(completed["id"], completed["status"], completed["outcome_summary"] or outcome_summary)
