# Batch 17 Decision Log

## Accepted

### Safe Copy Pi Runtime Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-17-review-staging.md`
  - Oracle round 2 confirmed the copy-runtime failure-coverage supplement closed the only remaining runtime-lane blocker
- oracle review:
  - `tests/core/test_pi_runtime.py` now covers directory-source rejection, destination-parent-missing rejection, and destination-boundary escape rejection
  - manual CLI evidence confirms the success path plus the new failure paths remain safe and durable
- notes:
  - the accepted Batch 17 runtime remains intentionally constrained to single-file UTF-8 copy with destination-only changed-files recording

### Copy Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-17-review-staging.md`
  - Oracle confirmed successful copy runs surface only the destination path through `resume.last_active_files` and preserve `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Copy Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-17-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - explicit multi-file copy requests still route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
- notes:
  - no supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 17 is closed and accepted
- next planning should continue Workstream A from the accepted copy Pi execution baseline without reopening sidecar submit or Grove scope
