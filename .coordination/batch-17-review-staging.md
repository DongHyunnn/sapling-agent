# Batch 17 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 17 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: safe copy Pi runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/71-batch-17-session-a-copy.md`
  - `.sisyphus/plans/72-agent-copy-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported copy Pi execution is now frozen as `copy relative/source.txt to relative/destination.txt`
  - successful copy runs duplicate one existing UTF-8 source file into one new destination file
  - missing-source, non-UTF-8 source, directory-source, existing-destination, and missing-parent cases fail safely with typed durable outcomes
  - append, exact-replace, safe write-create, safe overwrite, safe delete, safe rename, and safe move regressions remain green
  - Oracle round 2 accepted this lane after the copy-runtime failure-coverage supplement closed the remaining verification gap

### Lane: copy visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/71-batch-17-session-a-copy.md`
  - `.sisyphus/plans/73-agent-copy-visibility-coherence.md`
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
  - successful copy runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: copy boundary guards

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/71-batch-17-session-a-copy.md`
  - `.sisyphus/plans/74-agent-copy-boundary-guards.md`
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
  - explicit multi-file copy requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 17 remains inside the intended CLI-led, Pi-only copy boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 156 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `copy notes.txt to docs/copied.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `docs/copied.txt` created while `notes.txt` remains unchanged
- missing-source attempt:
  - `copy missing.txt to docs/later.txt`
  - result: `status = failed`, `outcome_summary = pi_source_not_found`
- existing-destination attempt:
  - `copy notes.txt to docs/copied.txt`
  - result: `status = failed`, `outcome_summary = pi_destination_already_exists`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["docs/copied.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `copy foo.py and bar.py to baz.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- safe copy Pi runtime core: needs follow-up
- copy visibility coherence: accepted
- copy boundary guards: accepted

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-17-decision-log.md`,
2. add the missing copy-runtime failure regressions for directory-source, missing-parent, and boundary escape,
3. re-verify locally,
4. run adversarial review round 2 after the supplement lands.

## Round 1 supplement implementation state

### Supplement lane: copy-runtime failure coverage

- Status: locally re-verified, pending adversarial review round 2
- Changed files observed:
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on the modified file
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for existing-destination, missing-parent, and boundary-escape failure cases
- Notes:
  - copy-specific runtime coverage now includes directory-source failure
  - copy-specific runtime coverage now includes destination-parent-missing failure
  - copy-specific runtime coverage now includes destination-parent boundary escape failure

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 159 tests in 13.025s`
  - `OK`
- Manual evidence:
  - successful copy still duplicates `notes.txt` to `docs/copied.txt` while leaving the source unchanged
  - missing destination parent still fails with `pi_destination_parent_missing`
  - destination-boundary escape still fails with `pi_target_path_outside_workspace` and does not create the outside file

## Oracle review round 2 result

- safe copy Pi runtime core: accepted
- copy visibility coherence: accepted
- copy boundary guards: accepted

## Batch 17 final state

- safe copy Pi runtime core: accepted
- copy visibility coherence: accepted
- copy boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-17-decision-log.md`,
2. update the cross-batch summary through Batch 17,
3. open the next Session A batch from the accepted copy Pi execution baseline.
