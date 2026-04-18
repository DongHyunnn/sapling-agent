# Batch 22 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 22 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: section-replace runtime core

- Status: locally re-verified, pending adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/91-batch-22-session-a-section-replace.md`
  - `.sisyphus/plans/92-agent-section-replace-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported section-replace Pi execution is now frozen as `replace text between "start" and "end" with "..." in relative/path.txt`
  - successful section-replace runs edit one existing UTF-8 workspace file while preserving both anchors
  - start-missing, end-missing, duplicate-start, duplicate-end, reversed-anchor, target-missing, target-directory, non-UTF-8, and boundary-escape cases fail safely with typed durable outcomes
  - append, explicit prepend, exact replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, anchored insert-after, anchored insert-before, and explicit replace-all regressions remain green

### Lane: section-replace visibility coherence

- Status: locally re-verified, pending adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/91-batch-22-session-a-section-replace.md`
  - `.sisyphus/plans/93-agent-section-replace-visibility-coherence.md`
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
  - successful section-replace runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: section-replace boundary guards

- Status: locally re-verified, pending adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/91-batch-22-session-a-section-replace.md`
  - `.sisyphus/plans/94-agent-section-replace-boundary-guards.md`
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
  - explicit multi-file section-replace requests route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
  - Batch 22 remains inside the intended CLI-led, Pi-only section-replace boundary

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 221 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `replace text between "BEGIN\n" and "END\n" with "new body\n" in notes.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` changed from `BEGIN\nold body\nEND\n` to `BEGIN\nnew body\nEND\n`
- missing-start-anchor attempt:
  - `replace text between "MISSING\n" and "END\n" with "new body\n" in notes.txt`
  - result: `status = failed`, `outcome_summary = pi_start_anchor_not_found`
- duplicate-start-anchor attempt:
  - `replace text between "BEGIN\n" and "END\n" with "new body\n" in dup_start.txt`
  - result: `status = failed`, `outcome_summary = pi_start_anchor_not_unique`
- non-UTF-8 target attempt:
  - `replace text between "BEGIN\n" and "END\n" with "new body\n" in binary.txt`
  - result: `status = failed`, `outcome_summary = pi_execution_failed`
- boundary-escape attempt:
  - `replace text between "BEGIN\n" and "END\n" with "new body\n" in escape.txt`
  - result: `status = failed`, `outcome_summary = pi_target_path_outside_workspace`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files = ["notes.txt"]`
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `replace text between "BEGIN" and "END" with "body" in foo.py and bar.py` routes to `grove` / `omo` with `status = pending`

## Pending review inputs

- adversarial review round 1 for Batch 22 lanes

## Next actions once pending inputs arrive

1. classify each Batch 22 lane as accepted / needs follow-up / rejected,
2. write the first Batch 22 decision log state,
3. apply only the narrowest supplement if the review finds real gaps,
4. run adversarial review round 2 after re-verification.
