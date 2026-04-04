from __future__ import annotations

from typing import Any

from sapling.config.loader import load_settings


def apply_decay(conn: Any, workspace_id: str) -> int:
    settings = load_settings().get("memory", {}).get("memory", {})
    decay_delta = float(settings.get("decay_delta", 0.05))
    stale_threshold = float(settings.get("stale_threshold", 0.5))
    rows = conn.execute(
        "SELECT id, confidence, status FROM candidate_skills WHERE workspace_id = ? AND status IN ('candidate', 'review_pending')",
        (workspace_id,),
    ).fetchall()
    updated_count = 0
    for row in rows:
        new_confidence = max(float(row["confidence"]) - decay_delta, 0.0)
        new_status = "stale" if new_confidence < stale_threshold else row["status"]
        conn.execute(
            "UPDATE candidate_skills SET confidence = ?, status = ? WHERE id = ?",
            (new_confidence, new_status, row["id"]),
        )
        updated_count += 1
    conn.commit()
    return updated_count
