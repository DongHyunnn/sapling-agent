# Batch 19 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 19 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: insert-before runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/79-batch-19-session-a-insert-before.md`
  - `.sisyphus/plans/80-agent-insert-before-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported insert-before Pi execution is now frozen as `insert "..." before "anchor" in relative/path.txt`
  - successful insert-before runs edit one existing UTF-8 workspace file when the anchor matches exactly once
  - missing-anchor, duplicate-anchor, target-missing, target-directory, non-UTF-8, and boundary-escape cases fail safely with typed durable outcomes
  - append, exact-replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, and anchored insert-after regressions remain green
  - Oracle round 2 accepted this lane after the insert-before-specific runtime failure regressions closed the remaining verification gap

### Lane: insert-before visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/79-batch-19-session-a-insert-before.md`
  - `.sisyphus/plans/81-agent-insert-before-visibility-coherence.md`
- Changed files observed:
  - `tests/core/test_session_lifecycle.py`
  - `tests/cli/test_cli_smoke.py`
  - `tests/core/test_explain.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain`
  - manual CLI verification completed
- Notes:
  - this lane closed as regression-only with no production-code change required
  - successful insert-before runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: insert-before boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/79-batch-19-session-a-insert-before.md`
  - `.sisyphus/plans/82-agent-insert-before-boundary-guards.md`
- Changed files observed:
  - `sapling/core/policy/scoring.py`
  - `tests/core/test_router.py`
  - `tests/core/test_scoring.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual boundary verification completed
- Notes:
  - explicit multi-file insert-before requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 19 remains inside the intended CLI-led, Pi-only insert-before boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 179 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `insert "beta\n" before "omega\n" in notes.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` changed from `alpha\nomega\n` to `alpha\nbeta\nomega\n`
- missing-anchor attempt:
  - `insert "beta\n" before "missing\n" in notes.txt`
  - result: `status = failed`, `outcome_summary = pi_anchor_text_not_found`
- duplicate-anchor attempt:
  - `insert "beta\n" before "omega\n" in duplicate.txt`
  - result: `status = failed`, `outcome_summary = pi_anchor_text_not_unique`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `insert "beta" before "alpha" in foo.py and bar.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- insert-before runtime core: needs follow-up
- insert-before visibility coherence: accepted
- insert-before boundary guards: accepted

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-19-decision-log.md`,
2. add the missing insert-before runtime failure regressions,
3. re-verify locally,
4. run adversarial review round 2 after the supplement lands.

## Round 1 supplement implementation state

### Supplement lane: insert-before runtime failure coverage

- Status: locally re-verified, pending adversarial review round 2
- Changed files observed:
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on the modified file
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for target-missing, non-UTF-8, boundary-escape, duplicate-anchor, and success cases
- Notes:
  - insert-before-specific runtime coverage now includes target-missing failure
  - insert-before-specific runtime coverage now includes target-directory failure
  - insert-before-specific runtime coverage now includes non-UTF-8 target failure
  - insert-before-specific runtime coverage now includes boundary-escape failure

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 183 tests in 15.923s`
  - `OK`
- Manual evidence:
  - successful insert-before still mutates `notes.txt` to `alpha\nbeta\nomega\n`
  - target-missing still fails with `pi_target_not_found`
  - non-UTF-8 target still fails with `pi_execution_failed`
  - boundary-escape still fails with `pi_target_path_outside_workspace` and leaves the outside file unchanged

## Oracle review round 2 result

- insert-before runtime core: accepted
- insert-before visibility coherence: accepted
- insert-before boundary guards: accepted

## Batch 19 final state

- insert-before runtime core: accepted
- insert-before visibility coherence: accepted
- insert-before boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-19-decision-log.md`,
2. update the cross-batch summary through Batch 19,
3. open the next Session A batch from the accepted insert-before Pi execution baseline.
