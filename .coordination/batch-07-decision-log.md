# Batch 07 Decision Log

## Accepted

- none yet

## Needs Follow-up

### Sidecar Candidate Contract Alignment
- status: needs follow-up
- evidence:
  - local re-verification recorded in `.coordination/batch-07-review-staging.md`
  - Oracle confirmed the direction is correct but the sidecar edge still accepts JSON boolean `revision` via `int(revision)`
- oracle review:
  - `sapling/api/handlers.py:223-226` still allows boolean `revision` to parse as an integer
  - `tests/api/test_sidecar_candidates.py:118-180` does not yet cover boolean/non-integer shape rejection
- notes:
  - keep the stable error surface unchanged
  - next batch must add shape-safe revision parsing and sidecar-level regression coverage for boolean revision input

### Replay Freeze Enforcement and Resume Regression
- status: needs follow-up
- evidence:
  - local re-verification recorded in `.coordination/batch-07-review-staging.md`
  - Oracle confirmed the success-path echo fix but found an expected-error-path fallback still using fixture input refs
- oracle review:
  - `sapling/evals/replay.py:55-60` still validates frozen fields against `fixture["input_refs"]` on the expected-`resume_not_available` path
  - `tests/evals/test_replay.py:51-65` does not yet cover expected-error fixtures with frozen IDs/timestamps for that path
- notes:
  - keep the fix localized to replay freeze semantics on the error path
  - next batch must close the fallback and add the missing regression

## Rejected

- none yet

## Next Planning Inputs

- Batch 08 should contain only two narrow lanes:
  - sidecar candidate review shape rejection for boolean/non-integer `revision`
  - replay resume-not-available freeze closure and regression coverage
