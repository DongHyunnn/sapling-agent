# Batch 09 Decision Log

## Accepted

### Contract Guards and Regression
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-09-review-staging.md`
  - Oracle confirmed the lane held the intended CLI-led boundary
- oracle review:
  - `tests/api/test_sidecar_contracts.py` locks supported request types
  - `tests/evals/test_contracts.py` rejects replay fixtures that would widen Batch 09 into submit transport scope
  - `tests/core/test_router.py` preserves routed-but-unstarted Grove/OMO behavior for complex work
- notes:
  - no supplement is needed for this lane

### Pi Execution Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-09-review-staging.md`
  - Oracle round 2 confirmed Pi capability validation is isolated from unrelated OMO defects and the runtime output is now task-coupled
- oracle review:
  - `sapling/core/runtime/pi_runtime.py` now validates only `capabilities["pi"]`
  - `tests/core/test_pi_runtime.py` proves malformed OMO metadata no longer blocks Pi runs
  - task-coupled execution output is covered by the updated runtime regressions
- notes:
  - Batch 09 still intentionally stops at descriptive artifact generation rather than file-changing Pi work
  - any future move into real workspace edits should be treated as a new batch scope, not as unfinished Batch 09

### Submit Lifecycle and Read Visibility
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-09-review-staging.md`
  - Oracle round 2 confirmed latest Pi outcome visibility is now stable and failed Pi runs are no longer finalized twice
- oracle review:
  - `sapling/core/sessions/lifecycle.py` resolves `latest_pi_execution` from persisted runs and no longer re-finalizes failed Pi runs
  - `sapling/core/resume/surface.py` preserves `latest_pi_execution` through truncation
  - lifecycle/resume/CLI regressions cover the new typed field and single-owner failure behavior
- notes:
  - sidecar/API `resume.get` remains snapshot-only by design in Batch 09 and was not widened in this scope

## Needs Follow-up

- none

## Rejected

- none yet

## Next Planning Inputs

- Batch 09 is closed and accepted
- next planning should continue Workstream A from the updated thin-loop baseline, especially around what the next level of “real” Pi execution should be and what Session A handoff artifacts are now needed for downstream workstreams
