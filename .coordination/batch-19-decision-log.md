# Batch 19 Decision Log

## Accepted

### Insert-Before Runtime Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-19-review-staging.md`
  - Oracle round 2 confirmed the explicit insert-before failure regressions closed the only remaining runtime-lane blocker
- oracle review:
  - `tests/core/test_pi_runtime.py` now explicitly covers target-missing, target-directory, non-UTF-8 target, and boundary-escape failures for insert-before
  - manual CLI evidence confirms the success path plus the new failure paths remain safe and durable
- notes:
  - the accepted Batch 19 runtime remains intentionally constrained to anchored insert-before on one existing UTF-8 file

### Insert-Before Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-19-review-staging.md`
  - Oracle confirmed successful insert-before runs surface only the edited path through `resume.last_active_files` and preserve `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Insert-Before Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-19-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - explicit multi-file insert-before requests still route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
- notes:
  - no supplement is needed for this lane

## Rejected

- none

## Needs Follow-up

- none

## Next Planning Inputs

- Batch 19 is closed and accepted
- next planning should continue Workstream A from the accepted insert-before Pi execution baseline without reopening sidecar submit or Grove scope
