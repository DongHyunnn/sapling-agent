# Batch 08 Review Staging

## Purpose

This file stages the locally re-verified implementation lanes for batch 08 so the next loop can classify them after adversarial review.

## Current lane status

### Lane: sidecar candidate review shape closure

- Status: accepted after Oracle batch review
- Plan source: `.sisyphus/plans/28-agent-sidecar-candidate-review-shape-closure.md`
- Changed files observed:
  - `sapling/api/handlers.py`
  - `tests/api/test_sidecar_candidates.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.api.test_sidecar_candidates tests.core.test_candidates tests.storage.test_candidate_skills tests.core.test_distill tests.core.test_session_lifecycle`
  - manual QA completed for boolean revision rejection and stale revision stability
- Notes:
  - boolean `revision` is now rejected before `int(...)` coercion can accept it
  - malformed-string and stale-revision conflict behavior remains intact
  - Oracle accepted this lane; minor remaining notes were non-blocking test breadth only

### Lane: replay resume-not-available freeze closure

- Status: accepted after Oracle batch review
- Plan source: `.sisyphus/plans/29-agent-replay-resume-not-available-freeze-closure.md`
- Changed files observed:
  - `sapling/evals/replay.py`
  - `tests/evals/test_replay.py`
- Local verification completed:
  - readback completed on both modified files
  - `lsp_diagnostics` reports no errors on modified files
  - `python3 -m unittest tests.evals.test_contracts tests.evals.test_replay tests.evals.test_runtime_handoff`
  - manual QA completed for expected-error frozen mismatch and aligned success-path replay
- Notes:
  - the expected-`resume_not_available` path no longer validates frozen fields against `fixture["input_refs"]`
  - replay regression now covers frozen IDs and timestamps on the expected-error path
  - Oracle accepted this lane; remaining notes were non-blocking path-breadth caveats only

## Oracle review result

- Oracle adversarial review completed for both lanes
- Classification summary:
  - sidecar candidate review shape closure: accepted
  - replay resume-not-available freeze closure: accepted

## Next actions after Oracle review

1. Record the accepted outcomes in `.coordination/batch-08-decision-log.md`.
2. Preserve the Oracle non-blocking caveats as optional future hardening notes only.
3. Reassess the broader project loop state before opening any new batch.
