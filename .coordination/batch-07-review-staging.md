# Batch 07 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for batch 07 so the next loop can classify them after adversarial review.

## Current lane status

### Lane: sidecar candidate contract alignment

- Status: needs follow-up after Oracle batch review
- Plan source: `.sisyphus/plans/26-agent-sidecar-candidate-contract.md`
- Changed files observed:
  - `sapling/api/handlers.py`
  - `tests/api/test_sidecar_candidates.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files; only pre-existing warnings remain
  - `python3 -m unittest tests.api.test_sidecar_candidates tests.core.test_candidates tests.storage.test_candidate_skills tests.core.test_distill tests.core.test_session_lifecycle`
  - manual QA completed for stale revision conflict and explicit filtered-list behavior
- Notes:
  - malformed `revision` parsing now maps to `candidate_revision_conflict`
  - sidecar-level stale revision regression now exists
  - accepted explicit filtered-list uncapped behavior remains intact
  - Oracle follow-up: boolean `revision` still passes `int(revision)` and sidecar tests do not yet cover that malformed shape

### Lane: replay freeze enforcement and resume regression

- Status: needs follow-up after Oracle batch review
- Plan source: `.sisyphus/plans/27-agent-replay-freeze-regression.md`
- Changed files observed:
  - `sapling/evals/replay.py`
  - `tests/evals/test_replay.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files; only pre-existing warnings remain
  - `python3 -m unittest tests.evals.test_contracts tests.evals.test_replay tests.evals.test_runtime_handoff`
  - manual QA completed for aligned resume replay and input-echo mismatch replay
- Notes:
  - `_enforce_frozen()` no longer falls back to `fixture["input_refs"]` on success-path replay validation
  - resume fixtures now freeze against `selected_session_id`, which is the replayed surface key
  - resume replay now fails deterministically when frozen validation relies on input-only echo
  - Oracle follow-up: the expected-`resume_not_available` path in `sapling/evals/replay.py` still validates frozen fields against `fixture["input_refs"]`

## Oracle review result

- Oracle adversarial review completed for both lanes
- Classification summary:
  - sidecar candidate contract alignment: needs follow-up
  - replay freeze enforcement and resume regression: needs follow-up

## Next actions after Oracle review

1. Record the two follow-up outcomes in `.coordination/batch-07-decision-log.md`.
2. Convert the boolean-revision gap and resume-not-available replay gap into the next `.sisyphus/plans/` batch.
3. Re-run plan critique before delegating the next implementation lanes.
