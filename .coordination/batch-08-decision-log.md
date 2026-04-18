# Batch 08 Decision Log

## Accepted

### Sidecar Candidate Review Shape Closure
- status: accepted
- evidence:
  - local re-verification recorded in `.coordination/batch-08-review-staging.md`
  - Oracle confirmed `sapling/api/handlers.py` now rejects boolean/non-integer `revision` while preserving the stable `candidate_revision_conflict` surface
- oracle review:
  - accepted as closing the exact Batch 07 boolean-revision gap without visible scope creep
- notes:
  - Oracle left only non-blocking test-breadth caveats such as float/null coverage

### Replay Resume-Not-Available Freeze Closure
- status: accepted
- evidence:
  - local re-verification recorded in `.coordination/batch-08-review-staging.md`
  - Oracle confirmed `sapling/evals/replay.py` no longer validates frozen fields against `fixture["input_refs"]` on the expected-`resume_not_available` path
- oracle review:
  - accepted as closing the exact Batch 07 replay error-path gap without visible scope creep
- notes:
  - Oracle left only non-blocking coverage-breadth caveats around the specific expected-error path exercised

## Needs Follow-up

- none yet

## Rejected

- none yet

## Next Planning Inputs

- no immediate follow-up batch is required for the Batch 07 cleanup scope
- reassess broader project-level DoD and remaining spec gaps before opening another batch
