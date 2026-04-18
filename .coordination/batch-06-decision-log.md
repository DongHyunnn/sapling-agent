# Batch 06 Decision Log

## Accepted

- none

## Needs Follow-up

### Replay Error and Freeze Closure
- status: needs follow-up
- evidence:
  - local re-verification recorded in `.coordination/batch-06-review-staging.md`
  - replay-focused tests and manual QA were green before adversarial review
- oracle review:
  - `sapling/evals/replay.py:14-20` still allows `_enforce_frozen()` to fall back to `fixture["input_refs"]`
  - the resume replay path still needs a regression proving echoed fixture input cannot satisfy frozen-field validation when replay output diverges
- notes:
  - keep the fix scoped to replay freeze enforcement semantics only
  - next batch must remove input echo as a valid frozen-field source for replayed output checks

## Rejected

### Candidate Error and Surface Closure
- status: rejected
- evidence:
  - local re-verification recorded in `.coordination/batch-06-review-staging.md`
  - filtered list semantics were locally validated, but the shipped sidecar error surface drifted from the documented contract
- oracle review:
  - `sapling/api/handlers.py:223-226` and `tests/api/test_sidecar_candidates.py:118-141` introduce and lock in `invalid_candidate_revision`
  - `sapling-spec-bundle/docs/12_v1_contracts.md:443-446` only permits `candidate_not_found`, `candidate_revision_conflict`, and `invalid_candidate_action`
  - sidecar-level coverage for stable `candidate_revision_conflict` is still missing
- notes:
  - do not add more sidecar error codes in the next batch
  - next batch must align malformed/stale revision handling with the documented stable error set and add sidecar-level regression coverage

## Next Planning Inputs

- Batch 07 should contain only two narrowly scoped lanes:
  - sidecar candidate contract alignment and sidecar-level `candidate_revision_conflict` regression coverage
  - replay freeze enforcement closure and resume replay regression against fixture-input echo
