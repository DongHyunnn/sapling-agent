# Batch 20 Decision Log

## Accepted

### Replace-All Runtime Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-20-review-staging.md`
  - Oracle round 2 confirmed the empty-needle guard and regression closed the only remaining runtime-lane blocker
- oracle review:
  - `_replace_all_in_workspace_file()` now rejects empty `old_text` with `pi_replace_text_empty`
  - `tests/core/test_pi_runtime.py` explicitly covers the empty-needle case alongside the other replace-all failure paths
- notes:
  - the accepted Batch 20 runtime remains intentionally constrained to explicit single-file replace-all semantics on one existing UTF-8 file

### Replace-All Visibility Coherence
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-20-review-staging.md`
  - Oracle confirmed successful replace-all runs surface only the edited path through `resume.last_active_files` and preserve `latest_pi_execution`
- oracle review:
  - `tests/core/test_session_lifecycle.py`, `tests/cli/test_cli_smoke.py`, and `tests/core/test_explain.py` stay contract-shaped
  - no separate file-specific blocker exists in this lane
- notes:
  - no supplement is needed for this lane

### Replace-All Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-20-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - explicit multi-file replace-all requests still route to pending Grove/OMO work
  - exact-replace remains distinct from replace-all
  - sidecar `task.submit` remains unsupported
- notes:
  - no supplement is needed for this lane

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 20 is closed and accepted
- next planning should continue Workstream A from the accepted replace-all Pi execution baseline without reopening sidecar submit or Grove scope
