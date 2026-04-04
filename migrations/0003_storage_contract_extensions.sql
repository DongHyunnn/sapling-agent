ALTER TABLE runtime_runs ADD COLUMN completed_at TEXT;
ALTER TABLE runtime_runs ADD COLUMN outcome_summary TEXT;

ALTER TABLE routing_decisions ADD COLUMN matched_rule_ids TEXT NOT NULL DEFAULT '[]';
ALTER TABLE routing_decisions ADD COLUMN considered_paths TEXT NOT NULL DEFAULT '[]';
ALTER TABLE routing_decisions ADD COLUMN requires_ack INTEGER NOT NULL DEFAULT 0;
ALTER TABLE routing_decisions ADD COLUMN outcome TEXT NOT NULL DEFAULT 'pending';

ALTER TABLE workspace_conventions ADD COLUMN contradiction_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE workspace_conventions ADD COLUMN source_session_ids TEXT NOT NULL DEFAULT '[]';
ALTER TABLE workspace_conventions ADD COLUMN confirmed_by_user INTEGER NOT NULL DEFAULT 0;
ALTER TABLE workspace_conventions ADD COLUMN tags TEXT NOT NULL DEFAULT '[]';

ALTER TABLE candidate_skills ADD COLUMN summary TEXT;
ALTER TABLE candidate_skills ADD COLUMN evidence_ids TEXT NOT NULL DEFAULT '[]';
ALTER TABLE candidate_skills ADD COLUMN source_session_ids TEXT NOT NULL DEFAULT '[]';
ALTER TABLE candidate_skills ADD COLUMN promotion_note TEXT;
ALTER TABLE candidate_skills ADD COLUMN dismissal_reason TEXT;

CREATE TABLE IF NOT EXISTS fallback_events (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  session_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  status TEXT NOT NULL,
  reason_code TEXT NOT NULL,
  created_at TEXT NOT NULL,
  proposed_action TEXT,
  next_action TEXT,
  decision_id TEXT,
  acknowledged_at TEXT,
  FOREIGN KEY (workspace_id) REFERENCES workspaces(id),
  FOREIGN KEY (session_id) REFERENCES sessions(id)
);
