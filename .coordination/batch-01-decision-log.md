# Batch 01 Decision Log

## Accepted

### Runtime guardrails
- status: accepted with follow-up moved to batch 02
- evidence:
  - local diagnostics clean
  - targeted unittest verification passed
  - manual CLI QA passed for start -> submit -> explain -> resume and invalid-session submit
- oracle review:
  - accepted as generally solid on happy paths, but follow-up required for non-start command workspace-creation behavior in `sapling/cli.py`
- notes:
  - keep current runtime failure recording change
  - do not treat the lane as fully closed until batch 02 contract guardrails land

### Surface parity
- status: accepted with follow-up moved to batch 02
- evidence:
  - local diagnostics clean
  - targeted CLI/API explain parity tests passed
  - manual CLI/API explain parity QA passed for the success path
- oracle review:
  - success-path parity is acceptable, but missing-workspace / missing-run failure parity is still unproven
- notes:
  - keep the `decision_id -> run_id` explain parity improvement
  - batch 02 must close the negative-path parity gap

### Regression gate
- status: accepted with follow-up moved to batch 02
- evidence:
  - local diagnostics clean
  - replay/eval and cross-surface verification suites passed
  - manual replay fixture QA passed for `submit_flow`
- oracle review:
  - current replay gate is useful but still brittle around exception handling and timestamp determinism
- notes:
  - keep the new replay fixture coverage
  - batch 02 must harden typed replay failure behavior and determinism guarantees

### Learned-state pipeline
- status: accepted with follow-up moved to batch 02
- evidence:
  - `lsp_diagnostics` clean on modified files
  - `python3 -m unittest tests.core.test_rule_miner tests.core.test_distill tests.core.test_router tests.core.test_session_lifecycle tests.storage.test_candidate_skills tests.storage.test_workspace_conventions` passed
  - `python3 -m unittest discover` passed
  - manual learned-state workflow showed `learned:successful-pi-execution` on the later run and matching explain payload
- oracle review:
  - lane is mostly additive, but follow-up is required for reviewed candidate-state preservation, fallback duplicate prevention, and a brittle test patch target
- notes:
  - keep the current deterministic convention merge behavior
  - batch 02 must harden reviewed candidate lifecycle semantics and fix the incorrect negative-path test patch

## Needs Follow-up

### Batch 02 follow-up themes
- status: planned
- evidence:
  - Oracle review flagged remaining contract gaps in runtime, explain parity, runtime-run invariants, replay determinism, and learned-state reviewed lifecycle handling.
- follow-up needed:
  - prevent non-start CLI commands from creating workspace state
  - close CLI/API explain negative-path parity gaps
  - validate runtime run statuses and deterministic run resolution assumptions
  - harden replay harness exception handling and timestamp determinism
  - preserve reviewed candidate-state semantics and prevent duplicate fallback candidate recreation

## Rejected

- none yet

## Next Planning Inputs

- to be filled from the final accepted / follow-up / rejected classification
