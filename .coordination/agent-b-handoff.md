# Agent B Handoff Note

## Scope completed

Agent B completed a narrow operational-hardening slice without changing execution semantics:

- SQLite connection hardening in `sapling/storage/db.py`
  - enables WAL
  - enables foreign keys
  - configures a 5s busy timeout
- Structured doctor/health expansion in `sapling/core/observability/health_report.py`
  - adds `sqlite_hardening` details
- Verification coverage added in:
  - `tests/storage/test_migrations.py`
  - `tests/core/test_observability.py`
  - `tests/api/test_sidecar_contracts.py`
  - `tests/cli/test_cli_smoke.py`
- Minimal repo automation baseline added:
  - `.github/workflows/pytest.yml`

## Concerns for other agents

### Shared doctor surface is now richer

`build_health_report()` now returns a new nested field:

- `sqlite_hardening`

It currently includes:

- `journal_mode`
- `foreign_keys`
- `busy_timeout_ms`
- `integrity_check`
- `foreign_key_violations`
- `wal_enabled`
- `busy_timeout_configured`
- `ok`

If another agent changes doctor-facing payload assumptions, preserve backward compatibility with the existing top-level fields:

- `db_status`
- `config_status`
- `bridge_status`
- `migration_status`
- `artifact_path_status`
- `audit_log_status`
- `supported_replay_fixture_types`
- `ok`

### SQLite bootstrap behavior changed globally

Any code path using `open_db()` now gets WAL + busy-timeout + foreign-key enforcement automatically.

That is intentional and should be treated as the new operational baseline unless a concrete incompatibility appears.

### CI baseline uses unittest discovery

The new GitHub Actions workflow runs:

`python -m unittest discover -s tests`

This was chosen because it matches verified local execution and does not assume extra tooling beyond editable install.

## What other agents should do

### Agent A

- Keep execution-loop work compatible with the enriched doctor surface.
- If workflow/result/event shapes stabilize, hand off the final shape so Agent B-style replay/recovery fixtures can be expanded safely.
- Do not bypass `open_db()` with ad-hoc SQLite connection setup unless the same hardening is preserved.

### Agent C

- Align any docs mentioning `sapling doctor` or operational readiness to reflect:
  - WAL/busy-timeout/foreign-key hardening exists
  - doctor now exposes structured SQLite hardening details
  - repo-managed CI baseline now exists
- Do not describe this as full recovery verification; it is operational hardening, not end-to-end crash-proofing.

### Agent D

- If growth/explain work needs health or operational evidence, prefer consuming structured sidecar-owned artifacts rather than inventing parallel status notes.
- Do not reinterpret doctor health as routing or growth authority; it remains an ops/diagnostics surface.

## Blockers

### Blocking dependency on Agent A for deeper replay/recovery work

The main blocker is still the final execution artifact shape owned by Agent A:

- runtime result shape
- run/event correlation details
- crash/restart expectations
- workflow-level replay target behavior

Until that is stable, do not finalize:

- workflow-level replay fixtures
- crash recovery assertions against the thin execution loop
- full end-to-end recovery verification

## Risks

### Health check cost may grow later

The doctor surface now runs SQLite integrity-oriented checks (`quick_check`, `foreign_key_check`). That is appropriate for the current local SQLite footprint, but may become more expensive if the DB becomes much larger.

### WAL assumptions remain local-first

WAL is the right default for the current local SQLite design, but it assumes same-host/local-disk usage. If future work introduces a different storage environment, revalidate rather than silently changing behavior.

### CI baseline is intentionally minimal

The workflow is deliberately narrow:

- single Python version
- no matrix
- no cache
- no packaging/release automation

That is fine for current repo maturity, but future automation work should build on it rather than replace it casually.

## Recommended next steps

1. Agent A stabilizes the final thin execution-loop result/event shape.
2. Agent B or a follow-up pass adds replay/recovery fixtures against that stabilized shape.
3. Agent C updates docs for doctor/ops/CI reality.
4. Any cross-scope changes should be requested through `.coordination/requests.md` rather than edited silently.
