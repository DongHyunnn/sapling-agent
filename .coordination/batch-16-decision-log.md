# Batch 16 Decision Log

## Accepted

### Safe Move Pi Runtime Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-16-review-staging.md`
  - Oracle round 2 confirmed the move-runtime failure-coverage supplement closed the only remaining runtime-lane blocker
- oracle review:
  - `tests/core/test_pi_runtime.py` now covers existing-destination failure and destination-boundary escape failure
  - manual CLI evidence confirms both failure paths remain durable and safe
- notes:
  - the accepted Batch 16 runtime remains intentionally constrained to single-file cross-directory move into an existing destination directory

### Move Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-16-review-staging.md`
  - Oracle confirmed successful move runs surface both paths through `resume.last_active_files` and preserve `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Move Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-16-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - explicit multi-file move requests still route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
- notes:
  - no supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 16 is closed and accepted
- next planning should continue Workstream A from the accepted move Pi execution baseline without reopening sidecar submit or Grove scope
