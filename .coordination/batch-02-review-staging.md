# Batch 02 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for batch 02 so the next loop can classify them after adversarial review.

## Current lane status

### Lane: cli / explain contract closure

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/08-agent-cli-explain-contract-closure.md`
- Changed files observed:
  - `sapling/cli.py`
  - `sapling/core/policy/explain.py`
  - `tests/cli/test_cli_smoke.py`
  - `tests/cli/test_explain_cli.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.cli.test_cli_smoke tests.api.test_sidecar_explain tests.api.test_sidecar_contracts tests.core.test_explain tests.cli.test_explain_cli`
  - manual QA completed for no-implicit-create focus failure and CLI/API explain missing-workspace parity
- Notes:
  - non-start CLI commands now require an attached workspace
  - CLI explain now returns `workspace_not_found` without creating state, matching API failure meaning

### Lane: runtime-run invariants

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/09-agent-runtime-run-invariants.md`
- Changed files observed:
  - `sapling/storage/repositories/runtime_runs.py`
  - `tests/storage/test_runtime_runs.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.storage.test_runtime_runs tests.core.test_explain tests.core.test_session_lifecycle`
  - `python3 -m unittest tests.storage.test_runtime_runs`
  - manual QA completed for invalid status rejection and deterministic latest-run resolution
- Notes:
  - runtime run statuses are now validated against allowed sets
  - decision-to-run resolution is ordered by `created_at DESC, id DESC`

### Lane: replay determinism

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/10-agent-replay-determinism.md`
- Changed files observed:
  - `sapling/evals/replay.py`
  - `sapling/evals/contracts.py`
  - `tests/evals/test_replay.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.evals.test_replay tests.evals.test_contracts tests.evals.test_runtime_handoff`
  - manual QA completed for direct replay entrypoint structured `runtime_handoff` error result
- Notes:
  - replay results now carry `fixture_type`, `ok`, `passed`, `mismatch_count`, and `mismatches`
  - targeted runtime_handoff failure paths now produce structured replay results

### Lane: learned reviewed lifecycle

- Status: locally re-verified, pending Oracle batch review result
- Plan source: `.sisyphus/plans/11-agent-learned-reviewed-lifecycle.md`
- Changed files observed:
  - `sapling/storage/repositories/candidate_skills.py`
  - `sapling/core/learning/distill.py`
  - `tests/storage/test_candidate_skills.py`
  - `tests/core/test_distill.py`
  - `tests/core/test_session_lifecycle.py`
- Local verification completed:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.storage.test_candidate_skills tests.core.test_distill tests.core.test_session_lifecycle`
  - `python3 -m unittest discover`
  - manual QA completed for reviewed-state preservation and dismissed-fallback duplicate prevention
- Notes:
  - reviewed candidate states remain sticky under later reinforcement
  - dismissed fallback candidate titles are no longer recreated by later distillation

## Oracle review outcome

- Classification summary:
  - `Runtime-Run Invariants`: accepted
  - `CLI / Explain Contract Closure`: needs follow-up
  - `Replay Determinism`: rejected for contract-overclaim
  - `Learned Reviewed Lifecycle`: rejected for contract drift beyond the scoped fix
- Concrete review findings:
  - `sapling/core/policy/explain.py` and the CLI explain path still do not implement or test the documented stable errors `decision_not_explainable` and `run_not_resolved`.
  - `sapling/evals/replay.py` still validates stored/readback behavior rather than true deterministic replay for some fixture types, so the lane overclaims replay determinism.
  - `sapling/storage/repositories/candidate_skills.py` now preserves reviewed states, but nearby learned lifecycle behavior still drifts from the broader candidate-review contract, including hidden review requirements and insufficient state-transition protection.

## Next actions

1. Accept the runtime-run invariants lane as closed for this batch.
2. Carry CLI/explain error-contract closure into batch 03.
3. Re-scope replay work in batch 03 around honest replay semantics rather than readback parity.
4. Re-scope learned lifecycle/candidate review work in batch 03 to close the broader contract drift.
