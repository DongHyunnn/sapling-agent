# Batch 21 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 21 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: prepend runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/87-batch-21-session-a-prepend.md`
  - `.sisyphus/plans/88-agent-prepend-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported prepend Pi execution is now frozen as `prepend "..." to relative/path.txt`
  - successful prepend runs mutate one existing UTF-8 workspace file by prepending the provided text verbatim
  - target-missing, directory-target, non-UTF-8, and boundary-escape cases fail safely with typed durable outcomes
  - append, exact-replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, anchored insert-after, anchored insert-before, and explicit replace-all regressions remain green
  - Oracle round 2 accepted this lane after the quoted-target prepend parser supplement closed the remaining runtime-local ambiguity

### Lane: prepend visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/87-batch-21-session-a-prepend.md`
  - `.sisyphus/plans/89-agent-prepend-visibility-coherence.md`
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
  - successful prepend runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: prepend boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/87-batch-21-session-a-prepend.md`
  - `.sisyphus/plans/90-agent-prepend-boundary-guards.md`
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
  - explicit multi-file prepend requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 21 remains inside the intended CLI-led, Pi-only prepend boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 145 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `prepend "beta\n" to notes.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` changed from `alpha\nomega\n` to `beta\nalpha\nomega\n`
- missing-target attempt:
  - `prepend "beta\n" to missing.txt`
  - result: `status = failed`, `outcome_summary = pi_target_not_found`
- non-UTF-8 target attempt:
  - `prepend "beta\n" to binary.txt`
  - result: `status = failed`, `outcome_summary = pi_execution_failed`
- boundary-escape attempt:
  - `prepend "beta\n" to escape.txt`
  - result: `status = failed`, `outcome_summary = pi_target_path_outside_workspace`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `prepend "beta" to foo.py and bar.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- prepend runtime core: needs follow-up
- prepend visibility coherence: accepted
- prepend boundary guards: accepted

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-21-decision-log.md`,
2. patch the quoted-target prepend parser hole and add the missing regression,
3. re-verify locally,
4. run adversarial review round 2 after the supplement lands.

## Round 1 supplement implementation state

### Supplement lane: quoted-target prepend parser hole

- Status: locally re-verified, pending adversarial review round 2
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for quoted single-target and explicit multi-file prepend cases
- Notes:
  - quoted targets such as `"docs/foo.py and notes.txt"` are treated as one valid single-file prepend target
  - explicit multi-file prepend requests such as `foo.py and bar.py` remain outside Pi execution

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 206 tests in 18.344s`
  - `OK`
- Manual evidence:
  - valid quoted prepend submit for `"docs/foo.py and notes.txt"` succeeds on Pi and prepends the file
  - explicit multi-file prepend still routes to pending `grove` / `omo`
  - successful prepend still leaves `resume.last_active_files` as a one-file list when resumed on the successful run

## Oracle review round 2 result

- prepend runtime core: accepted
- prepend visibility coherence: accepted
- prepend boundary guards: accepted

## Batch 21 final state

- prepend runtime core: accepted
- prepend visibility coherence: accepted
- prepend boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-21-decision-log.md`,
2. update the cross-batch summary through Batch 21,
3. open the next Session A batch from the accepted prepend Pi execution baseline.
