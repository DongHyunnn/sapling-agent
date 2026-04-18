# Batch 05 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for batch 05 so the next loop can classify them after adversarial review.

## Current lane status

### Lane: replay freeze discipline

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/20-agent-replay-freeze-discipline.md`
- Changed files observed:
  - `sapling/evals/contracts.py`
  - `sapling/evals/replay.py`
  - `tests/evals/test_contracts.py`
  - `tests/evals/test_replay.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.evals.test_contracts tests.evals.test_replay tests.evals.test_runtime_handoff`
  - manual QA completed for deterministic `alias_resolution` replay with preserved frozen ids only
- Notes:
  - `submit_flow` is no longer accepted as a replay fixture type
  - alias-creation replay now requires preserved `frozen_ids.workspace_id`

### Lane: candidate review surface reconciliation

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/21-agent-candidate-surface-reconciliation.md`
- Changed files observed:
  - `sapling/core/learning/candidates.py`
  - `sapling/api/handlers.py`
  - `sapling/storage/repositories/candidate_skills.py`
  - `tests/core/test_candidates.py`
  - `tests/api/test_sidecar_candidates.py`
  - `tests/storage/test_candidate_skills.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.core.test_candidates tests.api.test_sidecar_candidates tests.storage.test_candidate_skills tests.core.test_distill tests.core.test_session_lifecycle`
  - manual QA completed for promote payload semantics, sidecar `defer`, and active-review queue limit/visibility
- Notes:
  - promote now requires `note` again to match the authoritative `candidates.review` contract
  - `candidates.list` is capped to 10 visible active review items
  - sidecar `defer` remains reviewable and auditable

## Oracle review outcome

- Classification summary:
  - `Replay Freeze Discipline`: needs follow-up
  - `Candidate Review Surface Reconciliation`: needs follow-up
- Concrete review findings:
  - `sapling/evals/contracts.py` / `sapling/evals/replay.py` still leave `extension_safety` replay under-frozen and capable of throwing raw errors for malformed fixtures instead of returning structured replay mismatches.
  - `sapling/evals/replay.py` still cannot verify frozen fields against the actual replayed records for `fallback_readback` / `candidate_lifecycle_readback`; frozen checks only cover fixture inputs.
  - `sapling/api/handlers.py` still leaks raw integer parsing semantics for malformed candidate review revisions.
  - `sapling/core/learning/candidates.py` applies the visible queue cap to every filtered candidate list, not just the default active review surface described in the contract.

## Next actions

1. Carry replay fixture error-shaping and readback-freeze verification into batch 06.
2. Carry candidate review malformed-revision error shaping and filtered-list cap semantics into batch 06.
