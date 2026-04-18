# Batch 20 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 20 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: replace-all runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/83-batch-20-session-a-replace-all.md`
  - `.sisyphus/plans/84-agent-replace-all-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported replace-all Pi execution is now frozen as `replace all "old" with "new" in relative/path.txt`
  - successful replace-all runs mutate one existing UTF-8 workspace file and replace all matches
  - zero-match, target-missing, target-directory, non-UTF-8, and boundary-escape cases fail safely with typed durable outcomes
  - append, exact-replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, anchored insert-after, and anchored insert-before regressions remain green
  - Oracle round 2 accepted this lane after the empty-needle guard and runtime regression closed the remaining semantics hole

### Lane: replace-all visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/83-batch-20-session-a-replace-all.md`
  - `.sisyphus/plans/85-agent-replace-all-visibility-coherence.md`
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
  - successful replace-all runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: replace-all boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/83-batch-20-session-a-replace-all.md`
  - `.sisyphus/plans/86-agent-replace-all-boundary-guards.md`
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
  - explicit multi-file replace-all requests route to pending Grove/OMO work
  - exact-replace remains a separate exact-one-match family
  - sidecar `task.submit` remains unsupported

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 194 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `replace all "alpha" with "beta" in notes.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` changed from `alpha\nomega\nalpha\n` to `beta\nomega\nbeta\n`
- zero-match attempt:
  - `replace all "missing" with "beta" in notes.txt`
  - result: `status = failed`, `outcome_summary = pi_replace_text_not_found`
- non-UTF-8 target attempt:
  - `replace all "alpha" with "beta" in binary.txt`
  - result: `status = failed`, `outcome_summary = pi_execution_failed`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `replace all "alpha" with "beta" in foo.py and bar.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- replace-all runtime core: needs follow-up
- replace-all visibility coherence: accepted
- replace-all boundary guards: accepted

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-20-decision-log.md`,
2. patch the empty-needle replace-all hole and add an explicit regression,
3. re-verify locally,
4. run adversarial review round 2 after the supplement lands.

## Round 1 supplement implementation state

### Supplement lane: replace-all empty-needle guard

- Status: locally re-verified, pending adversarial review round 2
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for success, zero-match, empty-needle, and non-UTF-8 cases
- Notes:
  - replace-all now rejects empty `old_text` with `pi_replace_text_empty`
  - replace-all remains distinct from exact-replace and from insertion-style behavior

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 195 tests in 21.062s`
  - `OK`
- Manual evidence:
  - replace-all success still mutates `notes.txt` to `beta\nomega\nbeta\n`
  - zero-match still fails with `pi_replace_text_not_found`
  - empty-needle now fails with `pi_replace_text_empty`
  - non-UTF-8 target still fails with `pi_execution_failed`

## Oracle review round 2 result

- replace-all runtime core: accepted
- replace-all visibility coherence: accepted
- replace-all boundary guards: accepted

## Batch 20 final state

- replace-all runtime core: accepted
- replace-all visibility coherence: accepted
- replace-all boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-20-decision-log.md`,
2. update the cross-batch summary through Batch 20,
3. open the next Session A batch from the accepted replace-all Pi execution baseline.
