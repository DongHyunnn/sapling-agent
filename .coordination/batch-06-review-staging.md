# Batch 06 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for batch 06 so the next loop can classify them after adversarial review.

## Current lane status

### Lane: replay error and freeze closure

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/23-agent-replay-error-freeze.md`
- Changed files observed:
  - `sapling/evals/contracts.py`
  - `sapling/evals/replay.py`
  - `tests/evals/test_replay.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.evals.test_replay`
  - `python3 -m unittest tests.evals.test_contracts tests.evals.test_replay tests.evals.test_runtime_handoff`
  - manual QA completed for malformed `extension_safety` structured replay output and readback-freeze mismatch against replayed rows
- Notes:
  - malformed `extension_safety` fixtures now return structured replay results rather than raw `KeyError`
  - readback-freeze mismatches now compare against replayed first-row values rather than only fixture inputs

### Lane: candidate error and surface closure

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/24-agent-candidate-error-surface.md`
- Changed files observed:
  - `sapling/api/handlers.py`
  - `sapling/core/learning/candidates.py`
  - `tests/api/test_sidecar_candidates.py`
  - `tests/core/test_candidates.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.api.test_sidecar_candidates tests.core.test_candidates tests.storage.test_candidate_skills tests.core.test_distill tests.core.test_session_lifecycle`
  - manual QA completed for malformed revision error shaping and default-vs-filtered list semantics
- Notes:
  - malformed sidecar review revisions now return `invalid_candidate_revision`
  - the 10-item cap now applies only to the default visible review queue, not explicit filtered list queries

## Pending review inputs

- Oracle adversarial review for batch 06 lanes: completed

## Oracle review result

### Lane: replay error and freeze closure

- Oracle classification: needs follow-up
- Oracle blockers:
  - `_enforce_frozen()` in `sapling/evals/replay.py` still falls back to `fixture["input_refs"]`
  - resume replay coverage still needs a regression proving fixture-input echo cannot satisfy frozen-field validation when replay output differs

### Lane: candidate error and surface closure

- Oracle classification: rejected
- Oracle blockers:
  - sidecar review path introduced `invalid_candidate_revision`, which is outside the documented stable error set for `candidates.review`
  - sidecar-level regression coverage for `candidate_revision_conflict` is still missing

## Next actions once pending inputs arrive

1. Record the Oracle classifications in `.coordination/batch-06-decision-log.md`.
2. Convert the replay follow-up and candidate rejection into the next `.sisyphus/plans/` batch.
3. Re-run plan critique before delegating the next implementation lanes.
