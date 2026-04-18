# Batch 14 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 14 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: safe delete Pi runtime core

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/59-batch-14-session-a-delete.md`
  - `.sisyphus/plans/60-agent-delete-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported delete Pi execution is now frozen as `delete relative/path.txt`
  - successful delete runs remove one existing in-workspace file
  - missing-target and directory-target cases fail safely with typed durable outcomes
  - append, exact-replace, safe write-create, and safe overwrite regressions remain green

### Lane: delete visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/59-batch-14-session-a-delete.md`
  - `.sisyphus/plans/61-agent-delete-visibility-coherence.md`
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
  - successful delete runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: delete boundary guards

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/59-batch-14-session-a-delete.md`
  - `.sisyphus/plans/62-agent-delete-boundary-guards.md`
- Changed files observed:
  - `tests/core/test_router.py`
  - `tests/core/test_scoring.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual boundary verification completed
- Notes:
  - explicit multi-file delete requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 14 remains inside the intended CLI-led, Pi-only delete boundary
  - Oracle round 2 accepted this lane after the quoted-target delete scoring/routing supplement closed the remaining boundary-local ambiguity

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 120 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `delete notes.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` removed from the workspace
- missing-target attempt:
  - `delete missing.txt`
  - result: `status = failed`, `outcome_summary = pi_target_not_found`
- directory-target attempt:
  - `delete docs`
  - result: `status = failed`, `outcome_summary = pi_target_not_file`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `delete foo.py and bar.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- safe delete Pi runtime core: accepted
- delete visibility coherence: accepted
- delete boundary guards: needs follow-up

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-14-decision-log.md`,
2. patch the quoted-target delete scoring/routing hole and add the missing regressions,
3. re-verify the fix locally,
4. run adversarial review round 2 after the supplement lands.

## Round 1 supplement implementation state

### Supplement lane: quoted-target delete scoring/routing hole

- Status: locally re-verified, pending adversarial review round 2
- Changed files observed:
  - `sapling/core/policy/scoring.py`
  - `tests/core/test_scoring.py`
  - `tests/core/test_router.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for quoted single-target and explicit multi-file delete cases
- Notes:
  - quoted targets such as `"docs/foo.py and notes.txt"` are treated as one valid single-file delete target
  - explicit multi-file delete requests such as `delete foo.py and bar.py` remain outside Pi execution

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 122 tests in 10.780s`
  - `OK`
- Manual evidence:
  - valid quoted delete submit for `"docs/foo.py and notes.txt"` succeeds on Pi and removes the file
  - explicit multi-file delete still routes to pending `grove` / `omo`
  - `resume.last_active_files` still reflects the last successful delete path while pending Grove work remains unstarted

## Oracle review round 2 result

- safe delete Pi runtime core: accepted
- delete visibility coherence: accepted
- delete boundary guards: accepted

## Batch 14 final state

- safe delete Pi runtime core: accepted
- delete visibility coherence: accepted
- delete boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-14-decision-log.md`,
2. update the cross-batch summary through Batch 14,
3. open the next Session A batch from the accepted delete Pi execution baseline.
