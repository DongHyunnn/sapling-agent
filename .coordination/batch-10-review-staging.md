# Batch 10 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 10 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: Pi single-file execution core

- Status: rejected after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/38-batch-10-session-a-single-file-pi-execution.md`
  - `.sisyphus/plans/39-agent-pi-single-file-execution-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported Pi execution is now frozen as `append "..." to relative/path.txt`
  - supported tasks perform one real workspace edit and keep durable run outcome recording
  - ambiguous, multi-file, and unreadable-target paths fail safely with typed durable outcomes
  - Oracle rejection: the runtime can still follow a workspace-local symlink and write outside the workspace boundary
  - Oracle rejection: path-boundary validation must happen before any unsafe file write

### Lane: submit / resume file visibility

- Status: needs follow-up after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/38-batch-10-session-a-single-file-pi-execution.md`
  - `.sisyphus/plans/40-agent-submit-resume-file-visibility.md`
- Changed files observed:
  - `sapling/core/sessions/lifecycle.py`
  - `tests/core/test_session_lifecycle.py`
  - `tests/cli/test_cli_smoke.py`
  - `tests/core/test_explain.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain`
  - manual CLI verification completed
- Notes:
  - `last_active_files` now reflects the edited file for successful Pi file-edit runs
  - `latest_pi_execution` remains stable and typed
  - explain remains decision/run-contract shaped without widening into run-status payloads
  - Oracle follow-up: `last_active_files` is still derived by regex-parsing prose from `outcome_summary`
  - Oracle follow-up: the current regex fails for paths with spaces and is brittle against summary wording changes

### Lane: Session A boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/38-batch-10-session-a-single-file-pi-execution.md`
  - `.sisyphus/plans/41-agent-session-a-boundary-guards.md`
- Changed files observed:
  - `sapling/core/policy/scoring.py`
  - `tests/core/test_router.py`
  - `tests/api/test_sidecar_contracts.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual boundary verification completed
- Notes:
  - explicit multi-file file references now escalate out of Pi into pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 10 remains inside the intended CLI-led single-file boundary
  - Oracle accepted this lane as preserving the intended contract boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 73 tests in 4.818s`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `append "beta" to notes.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` changed from `alpha\n` to `alpha\nbeta\n`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `update foo.py and bar.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- Pi single-file execution core: rejected
- submit / resume file visibility: needs follow-up
- Session A boundary guards: accepted

## Round 1 supplement implementation state

### Supplement lane: Pi runtime boundary hardening

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/42-batch-10-round-1-supplement.md`
  - `.sisyphus/plans/43-agent-pi-runtime-boundary-hardening.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime`
  - manual runtime verification completed
- Notes:
  - workspace-local symlink escapes are now rejected with `pi_target_path_outside_workspace`
  - outside files remain unchanged after the failed run
  - normal in-workspace single-file appends still succeed
  - Oracle round 2 accepted this lane as closing the round-1 execution-safety finding

### Supplement lane: typed changed-file persistence

- Status: accepted after final Oracle closure review
- Plan sources:
  - `.sisyphus/plans/42-batch-10-round-1-supplement.md`
  - `.sisyphus/plans/44-agent-typed-changed-file-persistence.md`
- Changed files observed:
  - `migrations/0004_runtime_run_changed_files.sql`
  - `sapling/storage/repositories/runtime_runs.py`
  - `sapling/core/runtime/pi_runtime.py`
  - `sapling/core/sessions/lifecycle.py`
  - `tests/storage/test_runtime_runs.py`
  - `tests/core/test_session_lifecycle.py`
  - `tests/cli/test_cli_smoke.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files with LSP support; SQL LSP is unavailable for the new migration file
  - `python3 -m unittest tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.cli.test_cli_smoke tests.core.test_explain`
  - manual CLI verification completed
- Notes:
  - `runtime_runs.changed_files` now stores typed changed-file data durably
  - `last_active_files` is populated from typed persisted data rather than `outcome_summary` parsing
  - spaced/nested paths such as `docs/my notes.txt` now round-trip correctly
  - Oracle round 2 accepted the behavioral fix and the final closure review accepted the remaining storage-contract tail

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-10-decision-log.md`,
2. write a narrow Batch 10 supplement plan for the rejected/follow-up lanes only,
3. re-verify the supplement locally,
4. run adversarial review round 2 after the supplement lands.

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.cli.test_cli_smoke tests.core.test_explain`
- Result:
  - `Ran 41 tests in 4.231s`
  - `OK`
- Manual evidence:
  - symlink escape submit fails with `pi_target_path_outside_workspace` and leaves the outside file unchanged
  - valid spaced-path submit succeeds for `docs/my notes.txt`
  - `resume.last_active_files == ["docs/my notes.txt"]`
  - `latest_pi_execution` remains stable and typed
  - `decision.explain` shape remains unchanged

## Oracle review round 2 result

- Pi runtime boundary hardening: accepted
- typed changed-file persistence: accepted after final storage-contract tail fix

## Final storage-contract tail

- `tests/storage/test_migrations.py` now expects 4 migrations and verifies `runtime_runs.changed_files`
- `sapling-spec-bundle/docs/12_v1_contracts.md` now documents the durable `RuntimeRun.changed_files` field
- `python3 -m unittest tests.storage.test_migrations tests.storage.test_runtime_runs` passed locally before final review

## Final Oracle closure result

- Batch 10 tail: accepted
- Batch 10 overall: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-10-decision-log.md`,
2. update the cross-batch summary through Batch 10,
3. open the next Session A batch from the accepted single-file Pi execution baseline.
