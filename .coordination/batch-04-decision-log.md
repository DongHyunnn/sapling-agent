# Batch 04 Decision Log

## Accepted

### Replay Determinism Closure
- status: needs follow-up
- evidence:
  - local diagnostics clean
  - targeted replay unittest suite passed
  - manual QA proved deterministic direct `bridge_capability` replay from preserved fixture inputs
- oracle review:
  - `submit_flow` still expands beyond the documented replay harness set and does not freeze all generated ids/timestamps strongly enough
- notes:
  - keep the `bridge_capability` preserved-input fix and `artifact_refs` validation
  - batch 05 must narrow or harden the remaining replay fixture semantics

### Candidate Review Lifecycle Closure
- status: needs follow-up
- evidence:
  - local diagnostics clean
  - targeted candidate review suites passed
  - manual QA proved note-less promote, defer audit trail, and active-review-only default queue behavior
- oracle review:
  - the lane now conflicts with the documented `candidates.review` payload by making `note` optional for promote; review-surface limit and sidecar defer verification also remain incomplete
- notes:
  - keep the sidecar-visible defer audit trail and active-review queue default
  - batch 05 must reconcile the note requirement with the documented contract and close the review-surface limit gap

## Needs Follow-up

### Replay fixture scope and freezing discipline
- status: planned for batch 05
- evidence:
  - Oracle flagged hidden scope expansion and insufficient id/timestamp freezing in replay semantics.

### Candidate review contract reconciliation
- status: planned for batch 05
- evidence:
  - Oracle flagged promote-note contract drift and incomplete review-surface limit/defer verification.

## Rejected

- none yet

## Next Planning Inputs

- remove replay fixture scope expansion or explicitly freeze the remaining generated ids/timestamps
- reconcile `candidates.review` promote-note semantics with the documented contract
- pin the active review surface limit and strengthen sidecar defer verification
