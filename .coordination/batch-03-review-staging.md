# Batch 03 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for batch 03 so the next loop can classify them after adversarial review.

## Current lane status

### Lane: explain error contract

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/13-agent-explain-error-contract.md`
- Changed files observed:
  - `sapling/core/policy/explain.py`
  - `tests/core/test_explain.py`
  - `tests/api/test_sidecar_explain.py`
  - `tests/cli/test_explain_cli.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.core.test_explain tests.cli.test_explain_cli tests.api.test_sidecar_explain tests.api.test_sidecar_contracts`
  - manual QA completed for CLI/API `run_not_resolved` parity and unchanged happy path
- Notes:
  - direct decision lookup without a run now yields `decision_not_explainable`
  - run lookup with an unresolvable decision now yields `run_not_resolved`

### Lane: replay semantics

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/14-agent-replay-semantics.md`
- Changed files observed:
  - `sapling/evals/contracts.py`
  - `sapling/evals/replay.py`
  - `tests/evals/test_contracts.py`
  - `tests/evals/test_replay.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.evals.test_contracts tests.evals.test_replay tests.evals.test_runtime_handoff tests.core.test_observability`
  - `python3 -m compileall sapling tests`
  - manual QA completed for a direct structured `resume` replay result
- Notes:
  - `fallback` and `candidate_lifecycle` replay claims are now explicit readback fixture types
  - touched replay fixtures now distinguish true replay from readback semantics more honestly

### Lane: candidate review contract alignment

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/15-agent-candidate-review-contract.md`
- Changed files observed:
  - `sapling/core/learning/candidates.py`
  - `sapling/api/handlers.py`
  - `sapling/storage/repositories/candidate_skills.py`
  - `tests/api/test_sidecar_candidates.py`
  - `tests/storage/test_candidate_skills.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.api.test_sidecar_candidates tests.storage.test_candidate_skills tests.core.test_distill tests.core.test_session_lifecycle tests.api.test_sidecar_contracts`
  - manual QA completed for documented-payload promotion and stale transition rejection
- Notes:
  - hidden review confirmation requirements were removed from the shipped review path
  - non-reviewable candidate states now reject review actions with `invalid_candidate_action`

## Oracle review outcome

- Classification summary:
  - `Explain Error Contract`: accepted
  - `Replay Semantics`: needs follow-up
  - `Candidate Review Contract Alignment`: needs follow-up
- Concrete review findings:
  - `sapling/evals/replay.py` still uses live config in the `bridge_capability` path when fixture capabilities are absent, so that fixture is still not fully deterministic from preserved replay inputs.
  - `sapling/evals/contracts.py` / `tests/evals/test_contracts.py` still do not pin optional contract fields such as `artifact_refs`, leaving part of the replay fixture contract under-validated.
  - `sapling/core/learning/candidates.py` still requires `note` for `promote`, which tightens the documented `candidates.review` payload contract.
  - `sapling/core/learning/candidates.py` / `sapling/storage/repositories/candidate_skills.py` still do not enforce a surfaced active-review queue behavior or cover `defer` semantics strongly enough.

## Next actions

1. Accept the explain error contract lane as closed for this batch.
2. Carry replay determinism follow-up gaps into batch 04.
3. Carry candidate-review contract follow-up gaps into batch 04.
