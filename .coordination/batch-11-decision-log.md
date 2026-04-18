# Batch 11 Decision Log

## Accepted

### Exact-Replace Pi Runtime Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-11-review-staging.md`
  - Oracle round 2 confirmed the parser-hole supplement closed the only remaining runtime-local blocker
- oracle review:
  - valid single-file names containing literal ` and ` are no longer rejected incorrectly
  - true multi-file replace requests still remain outside Pi execution
- notes:
  - the accepted Batch 11 runtime remains intentionally constrained to exact replace on one existing UTF-8 workspace file

### Replace Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-11-review-staging.md`
  - Oracle confirmed successful replace runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane beyond the runtime parser issue
- notes:
  - no supplement is needed for this lane

### Replace Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-11-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - explicit multi-file replace requests still route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
- notes:
  - no supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 11 is closed and accepted
- next planning should continue Workstream A from the accepted exact-replace Pi execution baseline without reopening sidecar submit or Grove scope
