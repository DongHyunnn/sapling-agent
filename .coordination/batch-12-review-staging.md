# Batch 12 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 12 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: safe write-create Pi runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/51-batch-12-session-a-write-create.md`
  - `.sisyphus/plans/52-agent-write-create-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported write-create Pi execution is now frozen as `write "..." to relative/path.txt`
  - successful create runs write one new UTF-8 file in an existing workspace directory
  - overwrite, missing-parent, and workspace-boundary escapes fail safely with typed durable outcomes
  - append and exact-replace regressions remain green
  - Oracle round 2 accepted this lane after the write-parser/routing supplement closed the remaining runtime-local ambiguity

### Lane: create visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/51-batch-12-session-a-write-create.md`
  - `.sisyphus/plans/53-agent-create-visibility-coherence.md`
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
  - successful create runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: create boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/51-batch-12-session-a-write-create.md`
  - `.sisyphus/plans/54-agent-create-boundary-guards.md`
- Changed files observed:
  - `tests/core/test_router.py`
  - `tests/core/test_scoring.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual boundary verification completed
- Notes:
  - explicit multi-file create requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 12 remains inside the intended CLI-led, Pi-only write-create boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 102 tests in 8.058s`
  - `OK`

## Manual QA evidence

- supported quoted single-target CLI submit:
  - `write "alpha\n" to "docs/foo.py and notes.txt"`
  - result: `selected_runtime = pi`, `status = succeeded`, `docs/foo.py and notes.txt` created with `alpha\n`
- overwrite attempt:
  - `write "alpha\n" to docs/existing.txt`
  - result: `status = failed`, `outcome_summary = pi_target_already_exists`
- missing-parent attempt:
  - `write "alpha\n" to missing/new.txt`
  - result: `status = failed`, `outcome_summary = pi_parent_directory_missing`
- unquoted nested multi-file CLI submit:
  - `write "alpha" to docs/foo.py and bar.py`
  - result: routes to `grove` / `omo` with `status = pending`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["docs/foo.py and notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`

## Oracle review round 1 result

- safe write-create Pi runtime core: needs follow-up
- create visibility coherence: accepted
- create boundary guards: accepted

## Round 1 supplement implementation state

### Supplement lane: write-create parser hole

- Status: accepted after adversarial review round 2
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `sapling/core/policy/scoring.py`
  - `tests/core/test_pi_runtime.py`
  - `tests/core/test_scoring.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for quoted single-target and unquoted nested multi-file create cases
- Notes:
  - quoted targets such as `"docs/foo.py and notes.txt"` are treated as one valid single-file create target
  - unquoted nested multi-file requests such as `docs/foo.py and bar.py` remain outside Pi execution
  - Oracle round 2 accepted this supplement as closing the last runtime-core blocker

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 102 tests in 8.058s`
  - `OK`
- Manual evidence:
  - valid quoted create submit for `"docs/foo.py and notes.txt"` succeeds on Pi
  - unquoted nested multi-file create still routes to pending `grove` / `omo`
  - `resume.last_active_files == ["docs/foo.py and notes.txt"]`
  - `latest_pi_execution` remains stable and typed

## Round 2 updated local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 102 tests in 8.058s`
  - `OK`
- Manual evidence:
  - valid quoted create submit for `"docs/foo.py and notes.txt"` succeeds on Pi
  - unquoted nested multi-file create still routes to pending `grove` / `omo`
  - `resume.last_active_files == ["docs/foo.py and notes.txt"]`
  - `latest_pi_execution` remains stable and typed

## Oracle review round 2 result

- safe write-create Pi runtime core: accepted
- create visibility coherence: accepted
- create boundary guards: accepted

## Batch 12 final state

- safe write-create Pi runtime core: accepted
- create visibility coherence: accepted
- create boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-12-decision-log.md`,
2. update the cross-batch summary through Batch 12,
3. open the next Session A batch from the accepted write-create Pi execution baseline.
