# 09. Evaluation, Security, and Operations

## Evaluation categories
1. routing quality
2. resume quality
3. verifier usefulness
4. growth usefulness
5. runtime handoff stability

## Replay Harness

- Meta-Harness-derived lessons apply here, not in the sidecar memory or routing ownership layer.
- replay should operate on typed sidecar-owned artifacts, not free-form host transcripts alone.
- replay should allow deterministic re-checking of resume, routing, fallback, handoff, and extension safety behavior.

## Required fixture classes

- resume replay fixtures
- routing replay fixtures
- fallback state-machine fixtures
- handoff fidelity fixtures
- bridge capability mismatch fixtures
- extension declaration safety fixtures

## Handoff fidelity evaluation

- `RuntimeHandoff` artifacts must be auditable and replayable from sidecar-owned data.
- handoff validation should check payload completeness, correlation by `decision_id`, and verification requirement preservation.
- if Grove execution is deferred, recorded handoff artifacts must still remain replay-checkable.

## Security and safety
- local-first secrets handling
- bridge credentials isolation
- shell execution allowlist/guardrails
- artifact path sanitization
- no blind execution of generated code without verifier policy
- audit logs for runtime selection and tool actions

## Bridge and extension safety checks

- extension contributions must declare their surface explicitly before activation.
- bridge capability mismatches must produce typed diagnostic output.
- replay/eval should fail when an extension attempts to own memory, routing, or growth responsibilities.
- host adapter changes must remain explainable from sidecar-visible artifacts.

## Operations
- `sapling doctor`
- db integrity checks
- bridge connectivity checks
- migration checks
- pruning reports
- nightly summaries (optional)

## Operational checks

- `sapling doctor` should report bridge capability state as structured output.
- replay coverage gaps should be visible in ops reporting.
- handoff artifact presence and replayability should be inspectable without hidden host-only state.
