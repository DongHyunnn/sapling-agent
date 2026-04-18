# Batch 13 Decision Log

## Accepted

### Safe Overwrite Pi Runtime Core
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-13-review-staging.md`
  - Oracle confirmed the runtime supports the intended overwrite lane without widening beyond one in-workspace target
- oracle review:
  - overwrite works for one existing file
  - quoted conjunction targets stay single-target on Pi
  - missing-target failures remain typed and durable
- notes:
  - the accepted Batch 13 runtime remains intentionally constrained to one existing UTF-8 file overwrite lane

### Overwrite Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-13-review-staging.md`
  - Oracle confirmed successful overwrite runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Overwrite Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-13-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - explicit multi-file overwrite requests still route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
- notes:
  - no supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 13 is closed and accepted
- next planning should continue Workstream A from the accepted overwrite Pi execution baseline without reopening sidecar submit or Grove scope
