# Batch 09 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 09 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: Pi execution core

- Status: needs follow-up after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/31-batch-09-session-a-thin-execution-loop.md`
  - `.sisyphus/plans/32-agent-pi-execution-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - Pi execution now writes a durable `.sapling/pi-executions/<run_id>.md` artifact
  - runtime outcomes now record real execution meaning rather than synthetic success-only text
  - write failures are durably surfaced as `pi_execution_failed`
  - Oracle follow-up: current execution is still a fixed artifact write that only echoes task text rather than performing task-specific work
  - Oracle follow-up: Pi execution currently validates the full bridge capability map, so unrelated OMO capability defects can fail a Pi run

### Lane: submit lifecycle and read visibility

- Status: needs follow-up after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/31-batch-09-session-a-thin-execution-loop.md`
  - `.sisyphus/plans/33-agent-submit-lifecycle-visibility.md`
- Changed files observed:
  - `sapling/core/sessions/lifecycle.py`
  - `tests/core/test_session_lifecycle.py`
  - `tests/cli/test_cli_smoke.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_session_lifecycle tests.cli.test_cli_smoke tests.core.test_explain`
  - manual CLI verification completed
- Notes:
  - successful Pi submit now returns `host_brokered_execution`
  - resume-visible next steps now include the latest real Pi outcome text
  - submit/resume surfaces remain CLI-led with no transport expansion
  - Oracle follow-up: outcome visibility currently depends on prose appended into `recommended_next_steps`, which is ordering-dependent and truncation-sensitive
  - Oracle follow-up: failed Pi runs are completed again in `submit_task()` after `run_pi_task()` already marks them failed, splitting run-finalization ownership

### Lane: contract guards and regression

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/31-batch-09-session-a-thin-execution-loop.md`
  - `.sisyphus/plans/34-agent-contract-guards-and-regression.md`
- Changed files observed:
  - `tests/api/test_sidecar_contracts.py`
  - `tests/evals/test_contracts.py`
  - `tests/core/test_router.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router`
  - manual boundary verification completed
- Notes:
  - sidecar submit remains unsupported
  - Grove/OMO remains routed-but-unstarted for complex work
  - Batch 09 remains inside the CLI-led thin execution boundary
  - Oracle accepted this lane as holding the intended contract boundary without hidden scope expansion

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router`
- Result:
  - `Ran 62 tests in 4.001s`
  - `OK`

## Manual QA evidence

- CLI `submit` for a simple task now returns:
  - `selected_runtime = pi`
  - `status = succeeded`
  - `outcome_summary = host-brokered pi execution wrote .sapling/pi-executions/<run_id>.md ...`
  - `host_brokered_execution = true`
- CLI `resume` now includes:
  - `Latest Pi outcome: host-brokered pi execution wrote .sapling/pi-executions/<run_id>.md ...`
- Sidecar `task.submit` request returns:
  - `unsupported_request_type`
- Complex CLI submit still routes to:
  - `selected_mode = grove`
  - `selected_runtime = omo`
  - `status = pending`
  - `outcome_summary = null`

## Oracle review round 1 result

- Pi execution core: needs follow-up
- submit lifecycle and read visibility: needs follow-up
- contract guards and regression: accepted

## Round 1 supplement implementation state

### Supplement lane: Pi execution core follow-up

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/35-batch-09-round-1-supplement.md`
  - `.sisyphus/plans/36-batch-09-pi-runtime-follow-up.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - Pi capability validation is now isolated from unrelated OMO defects
  - artifact body and `outcome_summary` are now task-coupled rather than fixed canned output
  - Oracle round 2 accepted this lane as closing the round-1 capability-coupling and realism findings within Batch 09 scope

### Supplement lane: lifecycle typed-outcome follow-up

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/35-batch-09-round-1-supplement.md`
  - `.sisyphus/plans/37-batch-09-lifecycle-typed-outcome-follow-up.md`
- Changed files observed:
  - `sapling/core/sessions/lifecycle.py`
  - `sapling/core/resume/surface.py`
  - `tests/core/test_session_lifecycle.py`
  - `tests/core/test_resume_surface.py`
  - `tests/cli/test_cli_smoke.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain`
  - manual CLI verification completed
- Notes:
  - latest Pi outcome now lives in a stable typed `latest_pi_execution` field on resume
  - `recommended_next_steps` is back to operator guidance only
  - failed Pi runs are no longer finalized twice in lifecycle
  - Oracle round 2 accepted this lane as closing the round-1 visibility and failed-run ownership findings within Batch 09 scope

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-09-decision-log.md`,
2. write a narrow Batch 09 supplement plan for the two follow-up lanes only,
3. re-verify the supplement locally,
4. run adversarial review round 2 after the supplement lands.

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router`
- Result:
  - `Ran 67 tests in 4.638s`
  - `OK`
- Manual evidence:
  - Pi runtime succeeds even when unrelated OMO capability metadata is malformed
  - CLI submit returns the task-coupled Pi outcome summary
  - CLI resume exposes `latest_pi_execution` as a stable typed field

## Oracle review round 2 result

- Pi execution core follow-up: accepted
- lifecycle typed-outcome follow-up: accepted

## Batch 09 final state

- contract guards and regression: accepted
- Pi execution core: accepted after supplement
- submit lifecycle and read visibility: accepted after supplement

## Next actions after round 2

1. mark Batch 09 accepted in `.coordination/batch-09-decision-log.md`,
2. update the cross-batch progress summary with Batch 09 closure,
3. open the next batch plan from the updated post-Batch-09 state.
