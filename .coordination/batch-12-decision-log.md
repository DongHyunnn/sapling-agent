# Batch 12 Decision Log

## Accepted

### Safe Write-Create Pi Runtime Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-12-review-staging.md`
  - Oracle round 2 confirmed the quoted-target parser supplement closed the only remaining runtime-local blocker
- oracle review:
  - quoted conjunction targets such as `"docs/foo.py and notes.txt"` are now treated as one valid single-file create target
  - unquoted nested multi-file requests still remain outside Pi execution
- notes:
  - the accepted Batch 12 runtime remains intentionally constrained to one new-file write in an existing workspace directory

### Create Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-12-review-staging.md`
  - Oracle confirmed successful create runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane beyond the runtime parser issue
- notes:
  - no supplement is needed for this lane

### Create Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-12-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - explicit multi-file create requests still route to pending Grove/OMO work
  - sidecar `task.submit` remains unsupported
- notes:
  - no supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 12 is closed and accepted
- next planning should continue Workstream A from the accepted write-create Pi execution baseline without reopening sidecar submit or Grove scope
