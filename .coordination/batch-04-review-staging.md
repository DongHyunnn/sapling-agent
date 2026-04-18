# Batch 04 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for batch 04 so the next loop can classify them after adversarial review.

## Current lane status

### Lane: replay determinism closure

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/17-agent-replay-determinism-closure.md`
- Changed files observed:
  - `sapling/evals/contracts.py`
  - `sapling/evals/replay.py`
  - `tests/evals/test_contracts.py`
  - `tests/evals/test_replay.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.evals.test_contracts tests.evals.test_replay tests.evals.test_runtime_handoff`
  - manual QA completed for direct `bridge_capability` replay using preserved fixture inputs only
- Notes:
  - `bridge_capability` replay now requires preserved `input_refs.capabilities`
  - optional `artifact_refs` are now validated as part of the accepted fixture surface

### Lane: candidate review lifecycle closure

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/18-agent-candidate-review-lifecycle-closure.md`
- Changed files observed:
  - `sapling/core/learning/candidates.py`
  - `sapling/api/handlers.py`
  - `sapling/storage/repositories/candidate_skills.py`
  - `tests/api/test_sidecar_candidates.py`
  - `tests/storage/test_candidate_skills.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.api.test_sidecar_candidates tests.storage.test_candidate_skills tests.core.test_distill tests.core.test_session_lifecycle`
  - manual QA completed for documented-payload promotion, defer audit behavior, and default active-review queue listing
- Notes:
  - hidden promote-note requirement is removed from the shipped review path
  - defer now preserves reviewability while recording auditable event details
  - default `candidates.list` is pinned to the active review queue

## Oracle review outcome

- Classification summary:
  - `Replay Determinism Closure`: needs follow-up
  - `Candidate Review Lifecycle Closure`: needs follow-up
- Concrete review findings:
  - `sapling/evals/replay.py` still contains hidden scope expansion via the `submit_flow` fixture and does not freeze all created ids/timestamps strongly enough for the documented replay discipline.
  - `sapling/core/learning/candidates.py`, `sapling/api/handlers.py`, and `tests/api/test_sidecar_candidates.py` still drift from the documented `candidates.review` payload contract because promotion no longer requires `note` while the contract still lists it.
  - `sapling/core/learning/candidates.py` and `sapling/storage/repositories/candidate_skills.py` still do not enforce or verify the documented review-surface limit (`visible review candidates: max 10`) and defer semantics remain under-verified at the sidecar surface.

## Next actions

1. Carry replay follow-up into batch 05 with explicit fixture-scope narrowing and stronger frozen id/timestamp discipline.
2. Carry candidate review follow-up into batch 05 with explicit contract reconciliation for promotion-note semantics and active review queue limits.
