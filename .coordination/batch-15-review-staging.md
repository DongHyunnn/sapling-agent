# Batch 15 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for Batch 15 so the review loop can classify them after adversarial review.

## Current lane status

### Lane: safe rename Pi runtime core

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/63-batch-15-session-a-rename.md`
  - `.sisyphus/plans/64-agent-rename-runtime-core.md`
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `tests/core/test_pi_runtime.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs`
  - manual runtime verification completed
- Notes:
  - supported rename Pi execution is now frozen as `rename relative/old.txt to relative/new.txt`
  - successful rename runs move one existing in-workspace file within the same parent directory
  - missing-source, existing-destination, and cross-directory cases fail safely with typed durable outcomes
  - append, exact-replace, safe write-create, safe overwrite, and safe delete regressions remain green
  - Oracle round 2 accepted this lane after the quote-aware rename parser supplement closed the remaining runtime-local ambiguity

### Lane: rename visibility coherence

- Status: accepted after adversarial review round 1
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/63-batch-15-session-a-rename.md`
  - `.sisyphus/plans/65-agent-rename-visibility-coherence.md`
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
  - successful rename runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
  - `decision.explain` remains contract-shaped with no runtime-outcome payload widening

### Lane: rename boundary guards

- Status: accepted after adversarial review round 2
- Plan sources:
  - `.sisyphus/plans/30-master-main-function-roadmap.md`
  - `.sisyphus/plans/63-batch-15-session-a-rename.md`
  - `.sisyphus/plans/66-agent-rename-boundary-guards.md`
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
  - explicit multi-file rename requests route to pending Grove/OMO work
  - quoted same-directory conjunction rename targets remain on Pi
  - sidecar `task.submit` remains unsupported
  - Oracle round 2 accepted this lane after the quoted-target scoring/routing supplement closed the remaining boundary-local ambiguity

## Aggregated local verification

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 136 tests`
  - `OK`

## Manual QA evidence

- supported CLI submit:
  - `rename notes.txt to renamed.txt`
  - result: `selected_runtime = pi`, `status = succeeded`, `notes.txt` removed and `renamed.txt` created with the original contents
- supported quoted single-target CLI submit:
  - `rename "docs/foo.py and notes.txt" to "docs/renamed.txt"`
  - result: `selected_runtime = pi`, `status = succeeded`, `docs/foo.py and notes.txt` removed and `docs/renamed.txt` created
- missing-source attempt:
  - `rename missing.txt to later.txt`
  - result: `status = failed`, `outcome_summary = pi_source_not_found`
- existing-destination attempt:
  - `rename renamed.txt to done.txt`
  - result: `status = failed`, `outcome_summary = pi_destination_already_exists`
- explain:
  - remains contract-shaped and decision/run-focused
- resume:
  - `last_active_files` reflects both affected paths in deterministic order
  - `latest_pi_execution` reflects the same run and outcome summary
- unsupported sidecar submit:
  - `task.submit` returns `unsupported_request_type`
- explicit multi-file CLI submit:
  - `rename foo.py and bar.py to baz.py` routes to `grove` / `omo` with `status = pending`

## Oracle review round 1 result

- safe rename Pi runtime core: needs follow-up
- rename visibility coherence: accepted
- rename boundary guards: needs follow-up

## Next actions after round 1

1. record the round-1 lane classifications in `.coordination/batch-15-decision-log.md`,
2. patch the quote-aware rename separator hole in both runtime and scoring,
3. add regressions for valid quoted rename paths containing literal ` to `,
4. re-verify locally and run adversarial review round 2.

## Round 1 supplement implementation state

### Supplement lane: quote-aware rename parser hole

- Status: locally re-verified, pending adversarial review round 2
- Changed files observed:
  - `sapling/core/runtime/pi_runtime.py`
  - `sapling/core/policy/scoring.py`
  - `tests/core/test_pi_runtime.py`
  - `tests/core/test_scoring.py`
- Local verification completed:
  - readback completed on all modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
  - manual CLI verification completed for quoted ` and ` and quoted ` to ` rename cases
- Notes:
  - quoted rename targets such as `"docs/foo.py and notes.txt"` remain valid single-target requests
  - quoted rename targets such as `"docs/a to b.txt"` now remain valid single-target requests
  - explicit multi-file rename requests still remain outside Pi execution

## Round 2 local verification summary

- Combined targeted verification:
  - `python3 -m unittest tests.core.test_pi_runtime tests.storage.test_runtime_runs tests.core.test_session_lifecycle tests.core.test_resume_surface tests.cli.test_cli_smoke tests.core.test_explain tests.api.test_sidecar_contracts tests.evals.test_contracts tests.core.test_router tests.core.test_scoring`
- Result:
  - `Ran 138 tests in 10.803s`
  - `OK`
- Manual evidence:
  - valid quoted rename submit for `"docs/a to b.txt"` to `"docs/renamed.txt"` succeeds on Pi
  - explicit multi-file rename still routes to pending `grove` / `omo`
  - `resume.last_active_files` preserves deterministic two-path ordering for successful rename runs

## Oracle review round 2 result

- safe rename Pi runtime core: accepted
- rename visibility coherence: accepted
- rename boundary guards: accepted

## Batch 15 final state

- safe rename Pi runtime core: accepted
- rename visibility coherence: accepted
- rename boundary guards: accepted

## Next actions after closure

1. record full acceptance in `.coordination/batch-15-decision-log.md`,
2. update the cross-batch summary through Batch 15,
3. open the next Session A batch from the accepted rename Pi execution baseline.
