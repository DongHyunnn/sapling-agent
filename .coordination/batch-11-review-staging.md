# Batch 11 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 11 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: exact-replace Pi runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/46-batch-11-session-a-exact-replace.md`
  - `.sisyphus/plans/47-agent-exact-replace-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported exact-replace Pi execution is now frozen as `replace "old" with "new" in relative/path.txt`
  - exact-one-match replacements succeed on one existing UTF-8 workspace file
  - zero-match and multi-match replace requests fail safely with typed durable outcomes
  - append regressions remain green
  - Oracle round 2 accepted this lane after the parser-hole supplement closed the remaining runtime-local issue

### Lane: replace visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/46-batch-11-session-a-exact-replace.md`
  - `.sisyphus/plans/48-agent-replace-visibility-coherence.md`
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
  - successful replace runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening
  - Oracle accepted this lane with no separate blocker beyond the runtime parser issue

### Lane: replace boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/46-batch-11-session-a-exact-replace.md`
  - `.sisyphus/plans/49-agent-replace-boundary-guards.md`
- Changed files observed:
  - `tests/core/test_router.py`
  - `tests/core/test_scoring.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual boundary verification completed
- Notes:
  - explicit multi-file replace requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 11 remains inside the intended CLI-led, Pi-only exact-replace boundary
  - Oracle accepted this lane as preserving the intended boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 85 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `replace "beta" with "gamma" in notes.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` changed from `alpha\nbeta\n` to `alpha\ngamma\n`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `replace "old" with "new" in foo.py and bar.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- exact-replace Pi runtime core: needs follow-up
- replace visibility coherence: accepted
- replace boundary guards: accepted

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-11-decision-log.md`,
2. write a narrow Batch 11 supplement plan for the replace-parser hole only,
3. re-verify that supplement locally,
4. run adversarial review round 2 after the supplement lands.

## Round 1 supplement implementation state

### Supplement lane: exact-replace parser hole

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/50-batch-11-round-1-supplement.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for `docs/this and that.txt`
- Notes:
  - valid single-file replace requests are no longer rejected just because the filename contains ` and `
  - true multi-file replace requests still remain outside Pi execution
  - Oracle round 2 accepted this supplement as closing the last runtime-core blocker

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 86 tests in 7.457s`
  - `OK`
- Manual evidence:
  - valid replace submit for `docs/this and that.txt` succeeds on Pi
  - the file changes from `alpha\nbeta\n` to `alpha\ngamma\n`
  - `resume.last_active_files == ["docs/this and that.txt"]`
  - `latest_pi_execution` remains stable and typed

## Oracle review round 2 result

- exact-replace Pi runtime core: accepted
- replace visibility coherence: accepted
- replace boundary guards: accepted

## Batch 11 final state

- exact-replace Pi runtime core: accepted
- replace visibility coherence: accepted
- replace boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-11-decision-log.md`,
2. update the cross-batch summary through Batch 11,
3. open the next Session A batch from the accepted exact-replace Pi execution baseline.
