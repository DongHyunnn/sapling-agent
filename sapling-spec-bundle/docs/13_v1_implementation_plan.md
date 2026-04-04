# 13. Sapling v1 Implementation Plan

## Goal

Sapling v1 을 **resume-first persistent coding companion** 으로 구현한다.

이 계획의 목표는 다음 네 가지를 먼저 동작시키는 것이다.

1. workspace 재진입 시 context 복원
2. next-step recommendation surface 제공
3. explainable routing / fallback flow 제공
4. durable memory 와 growth candidate 를 안전하게 축적

## Scope

In scope:
- Sapling sidecar foundation
- normalized durable storage + append-only events + resume read model
- host-neutral plugin ↔ sidecar API
- resume / why this / fallback required / review candidates surface
- explicit fallback flow
- CLI start / resume / doctor / explain surface
- config loader for models / routing / verifiers / memory / bridges
- user-only candidate promotion
- deterministic replay and golden tests for core flows

Out of scope:
- full multi-host shipping
- auto-generated skill promotion
- heavy autonomous research loops
- unrestricted sidecar tool execution
- broad UI dashboard beyond the v1 surface

## Adaptation Boundaries

- Meta-Harness lessons enter through replay, handoff validation, and evaluation harness design.
- Claude Code lessons enter through bridge ergonomics, extension declaration, hook/command/skill packaging, and thin host adapter surfaces.
- Sapling’s sidecar-owned memory, routing, growth, and writeback remain unchanged by those adaptations.

## Build Order

### Slice 1 — Storage Foundation

Deliver:
- canonical `workspace_id` model
- sessions
- tasks
- session resume snapshots
- workspace resume head
- checkpoints
- runtime runs
- workspace conventions
- routing decisions
- candidate skills
- events / evidence records
- config-backed static rule definitions

QA:
- migrations apply cleanly
- repositories round-trip records correctly
- append-only events and current-state tables stay transactionally consistent
- configured rule IDs load deterministically from config

### Slice 2 — Resume Pipeline

Deliver:
- session lifecycle service
- resume snapshot writer
- workspace resume head reducer
- resume surface payload builder
- `checkpoint.create`, `session.focus`, and `workspace.pin_primary` business logic

QA:
- reopen returns deterministic resume payload
- concurrent sessions do not clobber each other’s session-local snapshots
- workspace resume head is derived by policy, not last-write-wins
- checkpoint, focus, and primary-pin behaviors update reducer inputs durably and deterministically

### Slice 3 — Host-Neutral Sidecar API

Deliver:
- envelope versioning
- `session.start`
- `resume.get`
- `doctor.get`
- `session.focus`
- `workspace.pin_primary`
- `fallback.get`
- `decision.explain`
- `fallback.respond`
- `candidates.list`
- `candidates.review`
- `checkpoint.create`
- stable result payloads and reason/error code enums
- bridge capability loading and extension contribution declaration

Interpretation:
- Slice 3 defines transport-level request/response contracts and adapter plumbing
- It does not by itself imply that all business behavior behind those endpoints is already fully implemented
- The first shipping landing is a loopback, workspace-bound sidecar adapter; global multi-workspace identity indexing is deferred

QA:
- request/response payloads validate against contract
- plugin adapter can call sidecar locally over JSON transport
- typed reason and error codes are stable
- endpoint stubs and adapters return contract-shaped payloads or contract-shaped errors
- success and error envelopes are uniform across all v1 calls
- `session.start` is the only flow that may create or attach a workspace/session pair
- `session.start` deterministically distinguishes attach vs create behavior
- `resume.get` supports explicit session resume and workspace-head resume without requiring a pre-existing `session_id`
- list operations return typed item shapes, including candidate revisions
- reducer-driving focus/pin signals are available through the host-neutral API
- bridge capability descriptors are visible to the sidecar without moving memory/routing ownership into the host adapter

### Slice 4 — Pi Runtime and Context

Deliver:
- Pi runtime default path integration
- AGENTS/rules loading and canopy compilation
- task creation before routing decisions

QA:
- simple execution can run on the Pi path in v1
- canopy compilation respects active-memory budget and workspace rules
- `task_id` is created before routing and handoff records reference it

### Slice 5 — Routing and Fallback Core

Deliver:
- Seed / Sapling / Grove mode selection
- routing decision recording
- explain surface
- explicit fallback_required flow
- static configured rule IDs plus routing statistics

QA:
- simple tasks stay on Seed or Sapling mode according to policy
- fallback blocks only the triggering session
- explain returns short_reason + confidence + matched rule references
- routing may ship with configured rule IDs before learned rule authoring exists

### Slice 6 — Interface and Command Surface

Deliver:
- `apps/sapling-cli/*`
- `sapling start`
- `sapling resume`
- `sapling doctor`
- `sapling explain <run_id>`
- config loader and override resolution
- runtime run recording for explain lookup
- `apps/sapling-api/*`
- `sapling/bridges/gateway_bridge/*`
- declarative extension contribution loading for commands/hooks/agents/skills/MCP descriptors

QA:
- CLI can start or attach a session
- CLI can resume by resolved workspace identity
- doctor checks db, config, bridge, and migrations
- explain resolves `run_id` to one deterministic routing decision before returning rationale
- explain returns `reason_code` and `short_reason`
- doctor returns structured top-level status fields
- API/gateway surface is explicitly mapped to the part_07 deliverable boundary
- extension declarations are bridge-visible but do not own memory, routing, or growth logic

### Slice 7 — Candidate and Convention Lifecycle

Deliver:
- convention observation → candidate → durable path
- candidate skill creation / review / promote / dismiss path
- confidence updates and decay hooks

QA:
- user-only promotion enforced
- stale candidates leave active review queue
- explicit confirmation durably affects convention status
- `candidates.list` and `candidates.review` return working business results, not only transport-valid stubs

### Slice 8 — Ops, Verification, and Replay Harness

Deliver:
- doctor basics
- health/report surfaces needed for v1
- replay harness for resume, routing, fallback, and candidate lifecycle
- golden contract tests
- bridge capability mismatch fixtures
- handoff fidelity fixtures
- extension declaration safety fixtures

QA:
- deterministic replay passes with frozen IDs/timestamps
- resume contract remains stable across replay fixtures
- fallback state transitions are auditable
- escalation recording remains internally auditable if implemented in the first slice
- workspace resume head selection is deterministic under concurrent session fixtures
- focus and primary-pin events deterministically affect workspace resume head selection
- handoff artifacts are replayable from sidecar-owned data
- bridge and extension safety failures are visible in structured evaluation output

### Slice 9 — Grove Handoff

Deliver:
- `RuntimeHandoff` payload emission and validation
- Grove-mode bridge handoff path if Grove execution is included in the first shipping slice

QA:
- `RuntimeHandoff` validates against `docs/12_v1_contracts.md`
- if Grove execution is deferred, the slice may be explicitly skipped and Grove remains a recorded routing outcome only

## Dependency Order

Hard dependencies:
- Slice 1 before everything else
- Slice 2 before plugin resume UX
- Slice 3 before adapter integration
- Slice 4 before routing decisions and explain/fallback UX
- Slice 5 before interface and execution-facing UX
- Slice 6 before review candidates flow
- Slice 7 before growth review surfaces are complete
- Slice 8 before declaring v1 core verified
- Slice 9 only if Grove execution is included in the first shipping slice

Recommended execution order:

1. Slice 1
2. Slice 2
3. Slice 3
4. Slice 4
5. Slice 5
6. Slice 6
7. Slice 7
8. Slice 8
9. Slice 9 (optional)

## Minimal Package Layout Target

```text
sapling/
├── apps/
├── configs/
├── sapling/
│   ├── core/
│   │   ├── memory/
│   │   ├── context/
│   │   ├── policy/
│   │   ├── learning/
│   │   └── observability/
│   ├── storage/
│   ├── bridges/
│   └── evals/
├── tests/
└── migrations/
```

This plan does not require full implementation of every subtree on day one; it fixes the minimum target layout so the v1 slices land consistently.

## Contract-First Rules

- implement against `docs/12_v1_contracts.md`
- keep schema examples in `schemas/` aligned with runtime payloads
- prefer typed structures over free-form durable notes
- keep plugin-specific shaping outside the sidecar core
- preserve host portability in all sidecar-owned payloads

## Testing Strategy

v1 verification should center on deterministic replay fixtures and contract tests.

Required harnesses:
- resume contract golden tests
- alias resolution replay tests
- fallback/escalation event-flow tests
- candidate lifecycle tests
- routing decision replay tests
- bridge capability mismatch tests
- handoff fidelity replay fixtures
- extension declaration safety tests

Rules:
- freeze timestamps and IDs in fixtures
- assert on structured payloads and state transitions
- avoid brittle exact-prose goldens where not required by contract

## Milestone Exit Criteria

### Foundation complete
- storage schema exists
- repositories pass unit tests
- session and workspace identity rules are implemented

### Resume complete
- workspace reopen yields deterministic resume payload
- resume payload respects active-memory budget
- concurrent session behavior is correct

### Routing/fallback complete
- routing decisions are recorded with reason codes
- explicit fallback confirmation works
- explain surface returns stable contract payloads

### Growth-candidate complete
- candidate creation works from repeated evidence
- promotion is user-only
- stale handling and decay exist

### v1 core verified
- replay harness passes
- golden contracts pass
- doctor/report basics exist

## Atomic Work Packages

Suggested work package order:

1. migrations + repository tests
2. session lifecycle + resume snapshot reducers
3. sidecar API envelope + `resume.get`
4. Pi runtime path + canopy compilation + task creation
5. routing decision recording + explain lookup + fallback flow
6. plugin adapter resume surface
7. CLI start/resume/doctor/explain + config loader + api/gateway surfaces
8. candidate listing/review/promote flow
9. replay harness + doctor/report basics + resume-head reducer fixtures
10. Grove handoff slice if included in the first shipping version

## Done Signal

Sapling v1 core is ready when a workspace can be reopened, the user sees a stable resume summary plus next steps, Sapling can explain its route, fallback is explicit, candidate review is controlled, and all of that is backed by deterministic contract and replay tests.
