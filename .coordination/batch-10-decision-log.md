# Batch 10 Decision Log

## Accepted

### Session A Boundary Guards
- status: accepted in adversarial review round 1
- evidence:
  - local re-verification recorded in `.coordination/batch-10-review-staging.md`
  - Oracle confirmed the lane preserved the intended CLI-led boundary without widening transport or Grove scope
- oracle review:
  - sidecar `task.submit` remains unsupported
  - explicit multi-file file refs still route to pending Grove/OMO work
  - explain remains contract-shaped
- notes:
  - no supplement is needed for this lane

### Pi Single-File Execution Core
- status: accepted after adversarial review round 2
- evidence:
  - local re-verification recorded in `.coordination/batch-10-review-staging.md`
  - Oracle round 2 confirmed the runtime now rejects workspace-local symlink escapes before mutation and preserves the accepted in-workspace single-file append path
- oracle review:
  - `sapling/core/runtime/pi_runtime.py` now resolves the target against the workspace root before writing
  - `tests/core/test_pi_runtime.py` covers the symlink escape/no-outside-write case
- notes:
  - the accepted Batch 10 runtime remains intentionally constrained to a single-file append lane

### Submit / Resume File Visibility
- status: accepted after final Oracle closure review
- evidence:
  - local re-verification recorded in `.coordination/batch-10-review-staging.md`
  - Oracle round 2 confirmed the runtime/lifecycle behavioral fix landed
  - final Oracle closure review confirmed the storage-contract tail is now closed
- oracle review:
  - `tests/storage/test_migrations.py` now expects 4 migrations and verifies the new `changed_files` column on upgrade
  - `sapling-spec-bundle/docs/12_v1_contracts.md` now documents durable `RuntimeRun.changed_files`
- notes:
  - the accepted behavioral fix in runtime/lifecycle remains unchanged
  - the final storage-contract tail is closed without widening runtime or explain scope

## Needs Follow-up

- none

## Rejected

- none

## Next Planning Inputs

- Batch 10 is closed and accepted
- next planning should continue Workstream A from the accepted single-file Pi execution baseline without reopening sidecar submit or Grove scope
