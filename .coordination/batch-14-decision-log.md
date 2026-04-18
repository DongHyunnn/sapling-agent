# Batch 14 Decision Log

## Accepted

### Safe Delete Pi Runtime Core
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-14-review-staging.md`
  - Oracle confirmed the runtime keeps delete constrained to one in-workspace file with typed failures for missing-target and directory-target cases
- oracle review:
  - `sapling/core/runtime/pi_runtime.py` stays inside the intended single-file delete scope
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Delete Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-14-review-staging.md`
  - Oracle confirmed successful delete runs surface correctly through `submit`, `resume.last_active_files`, and `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Delete Boundary Guards
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-14-review-staging.md`
  - Oracle round 2 confirmed the quoted-target delete scoring/routing supplement closed the only remaining boundary-local blocker
- oracle review:
  - `sapling/core/policy/scoring.py` now parses `delete ...` as an explicit target
  - `tests/core/test_scoring.py` covers the quoted single-target delete case
  - `tests/core/test_router.py` verifies quoted conjunction deletes stay on Pi while explicit multi-file deletes still escalate out
- notes:
  - no further supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 14 is closed and accepted
- next planning should continue Workstream A from the accepted delete Pi execution baseline without reopening sidecar submit or Grove scope
