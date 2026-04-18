# Batch 05 Decision Log

## Accepted

### Replay Freeze Discipline
- status: needs follow-up
- evidence:
  - local diagnostics clean
  - targeted replay unittest suite passed
  - manual QA proved deterministic `alias_resolution` replay from preserved frozen ids only
- oracle review:
  - `extension_safety` remains under-frozen and can still fail with raw errors; readback fixture frozen checks still only validate fixture inputs, not replayed records
- notes:
  - keep the `submit_flow` removal and `alias_resolution` frozen workspace id guard
  - batch 06 must close structured error behavior and readback freeze verification

### Candidate Review Surface Reconciliation
- status: needs follow-up
- evidence:
  - local diagnostics clean
  - targeted candidate review suites passed
  - manual QA proved promote-note enforcement, sidecar `defer`, and active-review queue cap/visibility
- oracle review:
  - malformed revision handling still leaks raw parse semantics and the 10-item cap currently applies to every filtered list, not just the default visible review queue surface
- notes:
  - keep the promote-note guard and active-review default queue behavior
  - batch 06 must close revision error shaping and filtered-list cap semantics

## Needs Follow-up

### Replay error-shaping and readback freeze verification
- status: planned for batch 06
- evidence:
  - Oracle flagged remaining replay drift in `extension_safety` and readback-frozen verification.

### Candidate review error-shaping and filtered-list semantics
- status: planned for batch 06
- evidence:
  - Oracle flagged malformed revision error shaping and over-broad cap semantics on filtered candidate lists.

## Rejected

- none yet

## Next Planning Inputs

- make replay malformed fixtures return structured mismatch/error results consistently
- verify frozen fields against actual replayed records for readback fixture types
- normalize malformed candidate review revision failures to stable contract-shaped errors
- restrict the 10-item cap to the intended default visible review queue semantics only
