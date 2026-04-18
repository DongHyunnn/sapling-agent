# Batch 01 Review Staging

## Purpose

This file stages the currently verified implementation lanes so the next loop can immediately classify them after the remaining background results arrive.

## Current lane status

### Lane: runtime guardrails

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/01-agent-runtime-guardrails.md`
- Changed files observed:
  - `sapling/core/sessions/lifecycle.py`
  - `sapling/cli.py`
  - `tests/core/test_session_lifecycle.py`
  - `tests/cli/test_cli_smoke.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.core.test_session_lifecycle tests.core.test_explain tests.cli.test_cli_smoke tests.core.test_router tests.core.test_pi_runtime`
  - manual QA completed for `start -> submit -> explain -> resume`
  - manual QA completed for invalid-session CLI submit typed error
- Notes:
  - Pi execution failures are now recorded as failed runs with resumable blocker state.
  - CLI error payloads are now typed JSON objects with stable error codes.

### Lane: surface parity

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/03-agent-surface-parity.md`
- Changed files observed:
  - `sapling/core/policy/explain.py`
  - `sapling/storage/repositories/runtime_runs.py`
  - `sapling/storage/repositories/__init__.py`
  - `tests/api/test_sidecar_explain.py`
  - `tests/cli/test_cli_smoke.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.api.test_sidecar_contracts tests.api.test_sidecar_explain tests.api.test_sidecar_http tests.cli.test_cli_smoke tests.core.test_explain`
  - manual CLI explain and equivalent API `decision.explain` by `decision_id` observed with matching shipped payload
- Notes:
  - `decision_id`-based explain now resolves and returns the associated `run_id`.
  - CLI/API explain payload parity for the shipped rationale fields is now pinned by tests.

### Lane: regression gate

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/04-agent-regression-gate.md`
- Changed files observed:
  - `sapling/evals/replay.py`
  - `sapling/evals/contracts.py`
  - `tests/evals/test_replay.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.evals.test_replay tests.evals.test_contracts`
  - `python3 -m unittest tests.core.test_session_lifecycle tests.core.test_router tests.core.test_explain tests.api.test_sidecar_explain tests.cli.test_cli_smoke`
  - direct replay/manual QA for the new `submit_flow` fixture returned zero mismatches
- Notes:
  - replay coverage now includes a deterministic combined shipped submit flow
  - the fixture validates explain/resume/growth-facing effects using stable booleans rather than transient IDs alone

### Lane: learned-state pipeline

- Status: locally re-verified, Oracle-reviewed, needs follow-up
- Plan source: `.sisyphus/plans/02-agent-learned-state-pipeline.md`
- Changed files observed:
  - `sapling/storage/repositories/candidate_skills.py`
  - `sapling/storage/repositories/workspace_conventions.py`
  - `tests/storage/test_candidate_skills.py`
  - `tests/storage/test_workspace_conventions.py`
  - `tests/core/test_distill.py`
  - `tests/core/test_session_lifecycle.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.core.test_rule_miner tests.core.test_distill tests.core.test_router tests.core.test_session_lifecycle tests.storage.test_candidate_skills tests.storage.test_workspace_conventions`
  - `python3 -m unittest discover`
  - manual learned-state QA completed for repeated successful Pi submits and later learned-rule visibility
- Notes:
  - candidate/convention merges are now deterministic and provenance-preserving
  - stale learned state can reactivate only when new evidence arrives
  - retired conventions remain inactive and do not leak learned routing signals back into visibility
  - Oracle follow-up still required for reviewed candidate-state preservation, fallback duplicate prevention, and one incorrect lifecycle test patch target

### Lane: docs reality sync

- Status: intentionally deferred until implementation surfaces settle
- Plan source: `.sisyphus/plans/05-agent-docs-reality-sync.md`
- Blocking reason: code-following lane; do not start before current batch acceptance is decided

## Oracle review outcome for runtime / surface / regression

- Classification: needs follow-up
- Concrete review findings:
  - `sapling/cli.py` still allows non-start commands such as `focus`, `pin-primary`, and `checkpoint` to create workspace state on a fresh directory.
  - `sapling/core/policy/explain.py` plus the CLI explain path still lack parity/error coverage for missing workspace and missing run cases.
  - `sapling/storage/repositories/runtime_runs.py` still accepts unconstrained status strings and uses an unordered `resolve_run_id_for_decision()` lookup.
  - `sapling/evals/replay.py` still has brittle replay behavior in `runtime_handoff` / `submit_flow` and does not yet prove timestamp determinism strongly enough.

## Next actions

1. Carry the Oracle-identified runtime/surface/regression gaps into batch 02 plan files.
2. Carry the Oracle-identified learned-state follow-up gaps into batch 02 plan files.
3. Keep docs lane deferred until batch 02 stabilizes the remaining shipped behavior.
