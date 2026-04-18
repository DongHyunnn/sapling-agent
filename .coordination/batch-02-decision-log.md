# Batch 02 Decision Log

## Accepted

### CLI / Explain Contract Closure
- status: needs follow-up
- evidence:
  - local diagnostics clean
  - targeted CLI/API explain and CLI smoke suites passed
  - manual QA proved no implicit workspace creation and missing-workspace parity
- oracle review:
  - the lane does not yet implement or test the documented stable errors `decision_not_explainable` and `run_not_resolved`
- notes:
  - keep the no-implicit-create fix
  - batch 03 must close the remaining documented explain error contract

### Runtime-Run Invariants
- status: accepted
- evidence:
  - local diagnostics clean
  - storage baseline and focused runtime-run suites passed
  - manual QA proved invalid status rejection and deterministic latest-run resolution
- oracle review:
  - no concrete contract drift found in the reviewed files for this lane
- notes:
  - accepted as closed for this batch

### Replay Determinism
- status: rejected
- evidence:
  - local diagnostics clean
  - touched replay suites passed
  - manual QA showed structured replay output for the targeted runtime_handoff error path
- oracle review:
  - the lane still validates stored/readback behavior rather than true replay determinism for key fixture classes, so the current name and acceptance claim are too strong
- notes:
  - batch 03 must narrow or redesign the replay lane around genuine deterministic replay semantics

### Learned Reviewed Lifecycle
- status: rejected
- evidence:
  - local diagnostics clean
  - targeted learned lifecycle suites passed
  - full unittest discovery passed
  - manual QA proved reviewed-state preservation and dismissed-fallback duplicate prevention
- oracle review:
  - broader candidate-review contract drift remains in nearby lifecycle behavior, including hidden review requirements and insufficient state-transition guarantees
- notes:
  - keep the sticky reviewed-state and duplicate-prevention fixes
  - batch 03 must close the surrounding candidate-review contract drift

## Needs Follow-up

### CLI / Explain documented error closure
- status: planned for batch 03
- evidence:
  - Oracle flagged missing implementation/test coverage for documented explain stable errors.

### Replay semantics alignment
- status: planned for batch 03
- evidence:
  - Oracle flagged that the replay lane overclaims determinism by validating readback behavior instead of true replay in key paths.

### Candidate review contract alignment
- status: planned for batch 03
- evidence:
  - Oracle flagged broader candidate-review drift outside the narrowly fixed reviewed-state preservation logic.

## Rejected

- Replay Determinism (batch 02 lane)
- Learned Reviewed Lifecycle (batch 02 lane)

## Next Planning Inputs

- Implement documented explain error semantics and tests.
- Re-scope replay fixtures so they prove deterministic replay rather than stored readback.
- Align candidate review lifecycle with the documented contract and remove hidden review requirements.
