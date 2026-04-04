# 07. API and Config Spec

## Internal APIs
- create_session
- load_session
- resume_session
- classify_request
- score_request
- select_runtime
- explain_decision
- get_roots_snapshot
- search_rings
- run_pi_task
- run_omo_task
- distill_outcome
- propose_rule
- propose_skill

## Host-Neutral Sidecar Surface

- Sidecar API remains the canonical contract surface for memory, routing, writeback, and growth-related state.
- Host adapters may expose commands, hooks, agents, skills, or MCP connections, but they do not become an alternative source of truth.
- `session.start`, `resume.get`, `doctor.get`, `session.focus`, `workspace.pin_primary`, and `checkpoint.create` remain the minimum v1 sidecar surface.
- The full v1 request inventory is defined in `docs/12_v1_contracts.md`; this section only marks the minimum required surface for the first shipping slice.

## Bridge and Extension Surface

- OpenCode remains the first adapter, but the bridge layer is specified as host-portable rather than OpenCode-exclusive.
- Claude Code-derived lessons apply only to extension packaging, bridge ergonomics, hook surfaces, and command/skill declaration patterns.
- Extension contributions are declarative and host-scoped.
- Extension contributions must not own durable memory, routing policy, growth logic, or long-term writeback.
- Extension contributions must not introduce new runtime modes beyond Seed / Sapling / Grove.

## CLI commands
- `sapling start`
- `sapling resume`
- `sapling doctor`
- `sapling explain <run_id>`

Deferred beyond the first v1 shipping surface:
- `sapling prune`
- `sapling grow`
- `sapling export`

## Config files
- `configs/models.yaml`
- `configs/routing.yaml`
- `configs/verifiers.yaml`
- `configs/memory.yaml`
- `configs/bridges.yaml`

## bridges.yaml Ownership

- `configs/bridges.yaml` owns bridge descriptors, transport settings, host adapter declarations, and extension contribution metadata for v1.
- `bridges.yaml` may describe commands, hooks, agents, skills, or MCP-backed contribution points.
- `bridges.yaml` must not redefine memory ownership, routing modes, or growth-writeback policy.
- Bridge capability loading and mismatch reporting must stay sidecar-readable and doctor-visible.

## v1 Non-Goals for Extensions

- no plugin-owned memory store
- no plugin-owned routing engine
- no plugin-owned growth loop
- no direct bypass of host-brokered execution policy
- no marketplace-style SDK surface in the first shipping slice
