# Batch 18 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 18 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: insert-after runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/75-batch-18-session-a-insert-after.md`
  - `.sisyphus/plans/76-agent-insert-after-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported insert-after Pi execution is now frozen as `insert "..." after "anchor" in relative/path.txt`
  - successful insert-after runs edit one existing UTF-8 workspace file when the anchor matches exactly once
  - missing-anchor, duplicate-anchor, target-missing, target-directory, non-UTF-8, and boundary-escape cases fail safely with typed durable outcomes
  - append, exact-replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, and safe copy regressions remain green
  - Oracle round 2 accepted this lane after the explicit insert-after failure regressions closed the remaining verification gap

### Lane: insert-after visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/75-batch-18-session-a-insert-after.md`
  - `.sisyphus/plans/77-agent-insert-after-visibility-coherence.md`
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
  - successful insert-after runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: insert-after boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/75-batch-18-session-a-insert-after.md`
  - `.sisyphus/plans/78-agent-insert-after-boundary-guards.md`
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
  - explicit multi-file insert requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 18 remains inside the intended CLI-led, Pi-only insert-after boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 171 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `insert "beta\n" after "alpha\n" in notes.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` changed from `alpha\nomega\n` to `alpha\nbeta\nomega\n`
- missing-anchor attempt:
  - `insert "beta\n" after "missing\n" in notes.txt`
  - result: `status = failed`, `outcome_summary = pi_anchor_text_not_found`
- duplicate-anchor attempt:
  - `insert "beta\n" after "alpha" in duplicate.txt`
  - result: `status = failed`, `outcome_summary = pi_anchor_text_not_unique`
- non-UTF-8 target attempt:
  - `insert "beta\n" after "alpha\n" in binary.txt`
  - result: `status = failed`, `outcome_summary = pi_execution_failed`
- boundary-escape attempt:
  - `insert "beta\n" after "alpha\n" in escape.txt`
  - result: `status = failed`, `outcome_summary = pi_target_path_outside_workspace`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `insert "beta" after "alpha" in foo.py and bar.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- insert-after runtime core: needs follow-up
- insert-after visibility coherence: accepted
- insert-after boundary guards: accepted

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-18-decision-log.md`,
2. ensure the insert-after-specific runtime failure regressions are explicit in `tests/core/test_pi_runtime.py`,
3. re-verify locally,
4. run adversarial review round 2 after the supplement lands.

## Oracle review round 2 result

- insert-after runtime core: accepted
- insert-after visibility coherence: accepted
- insert-after boundary guards: accepted

## Batch 18 final state

- insert-after runtime core: accepted
- insert-after visibility coherence: accepted
- insert-after boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-18-decision-log.md`,
2. update the cross-batch summary through Batch 18,
3. open the next Session A batch from the accepted insert-after Pi execution baseline.
