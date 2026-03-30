ALTER TABLE sessions ADD COLUMN last_focused_at TEXT;
ALTER TABLE workspaces ADD COLUMN primary_session_id TEXT;
ALTER TABLE workspaces ADD COLUMN primary_pinned_at TEXT;
