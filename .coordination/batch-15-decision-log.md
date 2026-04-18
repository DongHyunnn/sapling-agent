# Batch 15 Decision Log

## Accepted

### Safe Rename Pi Runtime Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-15-review-staging.md`
  - Oracle round 2 confirmed the quote-aware rename parser supplement closed the only remaining runtime-local blocker
- oracle review:
  - quoted conjunction targets and quoted ` to ` filenames remain valid single-target rename requests
  - missing-source, existing-destination, and cross-directory failures remain typed and durable
- notes:
  - the accepted Batch 15 runtime remains intentionally constrained to same-directory single-file rename semantics

### Rename Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-15-review-staging.md`
  - Oracle confirmed successful rename runs surface both paths through `resume.last_active_files` and preserve `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Rename Boundary Guards
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-15-review-staging.md`
  - Oracle round 2 confirmed the quoted-target scoring/routing supplement closed the remaining boundary-local blocker
- oracle review:
  - `sapling/core/policy/scoring.py` now mirrors the quote-aware rename handling used by the runtime
  - `tests/core/test_scoring.py` and `tests/core/test_router.py` cover the valid quoted rename edge cases while preserving explicit multi-file escalation
- notes:
  - no further supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 15 is closed and accepted
- next planning should continue Workstream A from the accepted rename Pi execution baseline without reopening sidecar submit or Grove scope
