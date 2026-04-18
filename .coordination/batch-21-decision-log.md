# Batch 21 Decision Log

## Accepted

### Prepend Runtime Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-21-review-staging.md`
  - Oracle round 2 confirmed the quoted-target prepend parser supplement closed the only remaining runtime-lane blocker
- oracle review:
  - quoted conjunction targets such as `"docs/foo.py and notes.txt"` are now treated as one valid single-file prepend request
  - explicit multi-file prepend requests still remain outside Pi execution
- notes:
  - the accepted Batch 21 runtime remains intentionally constrained to explicit single-file prepend on one existing UTF-8 file

### Prepend Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-21-review-staging.md`
  - Oracle confirmed successful prepend runs surface only the edited path through `resume.last_active_files` and preserve `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Prepend Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-21-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - explicit multi-file prepend requests still route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
- notes:
  - no supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 21 is closed and accepted
- next planning should continue Workstream A from the accepted prepend Pi execution baseline without reopening sidecar submit or Grove scope
