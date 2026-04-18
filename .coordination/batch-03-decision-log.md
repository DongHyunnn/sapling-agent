# Batch 03 Decision Log

## Accepted

### Explain Error Contract
- status: accepted
- evidence:
  - local diagnostics clean
  - targeted explain CLI/API/core test suite passed
  - manual QA proved CLI/API `run_not_resolved` parity and preserved happy path behavior
- oracle review:
  - no concrete contract drift found in the reviewed files for this lane
- notes:
  - accepted as closed for this batch

### Replay Semantics
- status: needs follow-up
- evidence:
  - local diagnostics clean
  - targeted replay suites passed
  - compile check passed
  - manual QA proved a structured direct replay result for the resume path
- oracle review:
  - `bridge_capability` still falls back to live config when fixture capabilities are absent, and optional contract fields like `artifact_refs` remain under-validated
- notes:
  - keep the replay-vs-readback fixture separation
  - batch 04 must close the remaining deterministic replay contract gap

### Candidate Review Contract Alignment
- status: needs follow-up
- evidence:
  - local diagnostics clean
  - targeted API/storage/core candidate review suites passed
  - manual QA proved documented-payload promotion and stale transition rejection
- oracle review:
  - `note` is still required for promote, which tightens the documented payload contract; defer and active-review queue semantics are still under-specified or under-verified
- notes:
  - keep the hidden confirmation removal and stale transition guard
  - batch 04 must reconcile note requirements and strengthen defer/review-queue semantics

## Needs Follow-up

### Replay determinism closure
- status: planned for batch 04
- evidence:
  - Oracle flagged remaining nondeterminism and under-validated optional replay fixture fields.

### Candidate review contract closure
- status: planned for batch 04
- evidence:
  - Oracle flagged remaining drift in promotion-note requirements and incomplete defer/review-queue semantics.

## Rejected

- none yet

## Next Planning Inputs

- remove remaining live-config fallback from replay semantics or make it explicit in fixture inputs
- validate or constrain optional replay fixture fields such as `artifact_refs`
- align promotion payload requirements with the documented candidate review contract
- strengthen `defer` and active-review queue semantics in candidate review behavior
