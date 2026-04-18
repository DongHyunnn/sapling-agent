# Batch 16 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 16 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: safe move Pi runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/67-batch-16-session-a-move.md`
  - `.sisyphus/plans/68-agent-move-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported move Pi execution is now frozen as `move relative/source.txt to relative/destination.txt`
  - successful move runs relocate one existing in-workspace file into an existing destination directory
  - missing-source, missing-parent, and existing-destination cases fail safely with typed durable outcomes
  - append, exact-replace, safe write-create, safe overwrite, safe delete, and safe rename regressions remain green
  - Oracle round 2 accepted this lane after the move-runtime failure-coverage supplement closed the remaining verification gap

### Lane: move visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/67-batch-16-session-a-move.md`
  - `.sisyphus/plans/69-agent-move-visibility-coherence.md`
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
  - successful move runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: move boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/67-batch-16-session-a-move.md`
  - `.sisyphus/plans/70-agent-move-boundary-guards.md`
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
  - explicit multi-file move requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 16 remains inside the intended CLI-led, Pi-only move boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 145 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `move notes.txt to docs/moved.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` removed and `docs/moved.txt` created with the original contents
- missing-source attempt:
  - `move missing.txt to docs/later.txt`
  - result: `status = failed`, `outcome_summary = pi_source_not_found`
- missing-parent attempt:
  - `move docs/moved.txt to missing/new.txt`
  - result: `status = failed`, `outcome_summary = pi_destination_parent_missing`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["docs/moved.txt", "notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `move foo.py and bar.py to baz.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- safe move Pi runtime core: needs follow-up
- move visibility coherence: accepted
- move boundary guards: accepted

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-16-decision-log.md`,
2. add the missing move-runtime failure regressions for existing-destination and destination-boundary escape,
3. re-verify locally,
4. run adversarial review round 2 after the supplement lands.

## Round 1 supplement implementation state

### Supplement lane: move-runtime failure coverage

- Status: locally re-verified, pending adversarial review round 2
- Changed files observed:
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on the modified file
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for existing-destination and destination-boundary failure cases
- Notes:
  - move-specific runtime coverage now includes existing-destination failure
  - move-specific runtime coverage now includes destination-parent boundary escape failure

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 147 tests in 12.195s`
  - `OK`
- Manual evidence:
  - successful move still relocates `notes.txt` to `docs/moved.txt`
  - existing destination still fails with `pi_destination_already_exists` and does not overwrite the destination file
  - destination-boundary escape still fails with `pi_target_path_outside_workspace` and does not create the outside file

## Oracle review round 2 result

- safe move Pi runtime core: accepted
- move visibility coherence: accepted
- move boundary guards: accepted

## Batch 16 final state

- safe move Pi runtime core: accepted
- move visibility coherence: accepted
- move boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-16-decision-log.md`,
2. update the cross-batch summary through Batch 16,
3. open the next Session A batch from the accepted move Pi execution baseline.
