# 12. Sapling v1 Contracts

## Purpose

이 문서는 Sapling v1 구현을 위한 **구체 계약 문서** 다.

- 고수준 제품 정체성은 `MASTER_SPEC.md` 를 따른다.
- 라우팅 의미론은 `docs/04_runtime_routing.md` 를 따른다.
- 데이터 어휘는 `docs/05_data_architecture.md` 를 따른다.
- API/CLI/config 표면은 `docs/07_api_and_config.md` 를 따른다.

이 문서는 위 문서들을 대체하지 않고, v1 구현에 필요한 **정확한 필드, 상태 전이, 쓰기 규칙, 동시성 규칙** 을 고정한다.

## Locked v1 Invariants

- Sapling은 **OpenCode-first, host-portable** 구조를 유지한다.
- OpenCode plugin 은 thin host adapter 이다.
- Sapling sidecar 가 memory, routing, writeback, growth, reduction 을 소유한다.
- tool execution 은 v1 에서 **host-brokered** 다.
- 주된 사용자 흐름은 **resume my work and help me continue intelligently** 다.
- growth 는 quiet-by-default 이고, 중요한 행동만 명시적으로 surfaced 한다.
- fallback 은 자동이 아니라 **explicit confirmation** 이다.
- candidate promotion 은 **user-only** 다.

## External Lessons Boundary Rules

- Meta-Harness-derived ideas apply only to replay, handoff validation, evaluation fixtures, and improvement harnesses.
- Claude Code-derived ideas apply only to bridge ergonomics, extension declaration, command surfaces, hook surfaces, and plugin packaging patterns.
- Neither source may move memory, routing, growth, or writeback ownership away from the Sapling sidecar.
- Any imported pattern must pass through typed Sapling-native contracts rather than introduce a second source of truth.

## Core Schemas

### `ResumeSnapshot`

목적: session 또는 workspace 재진입 시 보여줄 최신 resumable state.

Required:
- `workspace_id`
- `snapshot_id`
- `snapshot_timestamp`
- `resume_reason` (`reopen` | `manual_resume` | `checkpoint_resume` | `crash_recovery`)
- `task_summary`
- `recommended_next_steps`

Optional:
- `open_questions`
- `last_active_files`
- `last_active_artifacts`
- `workspace_conventions`
- `blockers`
- `routing_hint`
- `why_this_available`
- `source_session_ids`

Rules:
- session-local snapshot 과 workspace resume head 는 분리한다.
- 최신 snapshot 자체는 replace-on-write 다.
- UI 기본 surface 는 summary + suggested next actions 다.

### `WorkspaceConvention`

목적: workspace shared durable behavior 를 표현한다.

Required:
- `workspace_id`
- `key`
- `statement`
- `status` (`observed` | `candidate` | `durable` | `stale` | `retired`)
- `confidence`
- `evidence_count`
- `last_seen_at`

Optional:
- `contradiction_count`
- `source_session_ids`
- `confirmed_by_user`
- `tags`

Rules:
- merge by normalized convention key
- contradiction 와 reinforcement 를 함께 기록한다
- explicit user confirmation 은 durable 승격을 허용한다

### `RoutingDecision`

목적: runtime/path 선택과 그 근거를 추적한다.

Mode mapping:
- `seed` = `Seed Mode` in `docs/04_runtime_routing.md`
- `sapling` = `Sapling Mode` in `docs/04_runtime_routing.md`
- `grove` = `Grove Mode` in `docs/04_runtime_routing.md`
- `fallback_host` is not a routing mode; it is a host-delegation outcome after an explicit fallback flow

Required:
- `decision_id`
- `workspace_id`
- `session_id`
- `task_id`
- `selected_mode` (`seed` | `sapling` | `grove`)
- `selected_runtime` (`pi` | `omo` | `host`)
- `reason_code`
- `confidence`
- `created_at`

Optional:
- `matched_rule_ids`
- `considered_paths`
- `requires_ack`
- `outcome` (`pending` | `accepted` | `rejected` | `succeeded` | `failed` | `overridden`)

Rules:
- explain surface 는 `decision_id` 기준으로 조회 가능해야 한다
- fallback / escalation reason 은 typed reason code 를 가진다
- audit log 와 replay 가 가능해야 한다
- `selected_runtime=host` 는 host-delegation outcome 이며 새 routing mode 를 추가하지 않는다

### `Task`

목적: routing, runtime handoff, and resume work items 의 stable join key.

Required:
- `task_id`
- `workspace_id`
- `session_id`
- `title`
- `status`
- `created_at`

Optional:
- `summary`
- `parent_task_id`

Rules:
- `task_id` is sidecar-owned and must be created before `RoutingDecision` or `RuntimeHandoff` references it
- one active task may produce multiple decisions over time, but each decision must point back to one stable `task_id`

Status enum:
- `active`
- `blocked_on_user`
- `completed`
- `cancelled`

### `CandidateSkill`

목적: 승격 전 reusable pattern 후보를 표현한다.

Required:
- `candidate_id`
- `workspace_id`
- `title`
- `status` (`candidate` | `review_pending` | `promoted` | `dismissed` | `stale`)
- `confidence`
- `occurrence_count`
- `created_at`

Optional:
- `summary`
- `evidence_ids`
- `source_session_ids`
- `promotion_note`
- `dismissal_reason`
- `revision`

Rules:
- user-only promotion
- stale candidate 는 active review queue 에 남지 않는다
- promotion/dismissal 은 append-only event 로도 남겨야 한다
- mutable candidate records must carry a `revision` for optimistic concurrency

### `FallbackEvent`

목적: explicit fallback approval flow 를 durably track 한다.

Required:
- `event_id`
- `workspace_id`
- `session_id`
- `event_type` (`fallback_required` | `fallback_approved` | `fallback_rejected`)
- `reason_code`
- `created_at`
- `status` (`pending` | `approved` | `rejected` | `resolved`)

Optional:
- `proposed_action`
- `next_action`
- `decision_id`
- `acknowledged_at`

Rules:
- plugin must receive and surface `fallback_required`
- fallback blocks only the triggering session by default
- approval/rejection writes are immediate and append-only

### `EscalationEvent`

목적: explicit escalation approval flow 가 surfaced 될 경우 그 상태를 추적한다.

Required:
- `event_id`
- `workspace_id`
- `session_id`
- `event_type` (`escalation_required` | `escalation_approved` | `escalation_rejected`)
- `reason_code`
- `created_at`
- `status` (`pending` | `approved` | `rejected` | `resolved`)

Optional:
- `proposed_action`
- `next_action`
- `decision_id`
- `acknowledged_at`

Rules:
- v1 core may record escalation events even if fallback is the only mandatory blocking UX
- if escalation approval is surfaced, it follows the same event semantics as fallback

### `Checkpoint`

목적: milestone-safe durable write and resume anchor.

Required:
- `checkpoint_id`
- `workspace_id`
- `session_id`
- `created_at`
- `reason`
- `snapshot_id`

Optional:
- `note`
- `source_decision_id`

Rules:
- checkpoint creation must durably link to the associated resume snapshot
- checkpoint history is append-only

### `RuntimeRun`

목적: CLI/API explain surface 가 참조하는 실행 단위.

Required:
- `run_id`
- `workspace_id`
- `session_id`
- `decision_id`
- `selected_mode`
- `selected_runtime`
- `status`
- `created_at`

Optional:
- `completed_at`
- `outcome_summary`
- `changed_files`

Rules:
- one `run_id` must resolve to exactly one `decision_id` in v1 explain flow
- `sapling explain <run_id>` 는 이 매핑을 사용해 routing rationale 을 조회한다
- `changed_files` 는 successful runtime write 가 실제로 바꾼 relative file paths 를 durable typed list 로 기록한다
- downstream resume visibility 는 `changed_files` 를 사용해 `last_active_files` 를 구성하며, `outcome_summary` prose parsing 에 의존하지 않는다

Status enum:
- `pending`
- `running`
- `succeeded`
- `failed`
- `cancelled`

## Host-Neutral API Envelope

v1 sidecar API 는 하나의 host-neutral envelope 를 사용한다.

Required envelope fields:
- `version`
- `request_id`
- `timestamp`
- `workspace_ref` (optional only for `session.start` when host context will derive it)
- `session_id` (optional for workspace-resolution and session-start flows)
- `type`
- `payload`

`workspace_ref`:
- `workspace_id` 는 canonical key 다
- `path_alias` 와 `host_alias` 는 alias/evidence 다

Slice 3 local implementation note:
- the first local sidecar landing is **workspace-bound** rather than global multi-workspace indexed resolution
- in this slice, actual lookup is supported only through local workspace context plus `path_alias`, with optional `workspace_id` verification inside that context
- `host_alias`, `repo_fingerprint`, and `worktree_id` remain carried fields but are not active lookup keys until a later identity/index slice

Shape:
- `workspace_id`
- optional `path_alias`
- optional `host_alias`
- optional `repo_fingerprint`
- optional `worktree_id`

Resolution rules:
1. explicit `workspace_id` match when the local sidecar already has workspace context
2. matching normalized `path_alias`
3. create new workspace record only in explicit attach/start flows

Deferred beyond the first local sidecar slice:
- `host_alias`
- `repo_fingerprint`
- `worktree_id`

Conflict rules:
- if aliases disagree but the current local sidecar can reconcile them inside one workspace context, the reconciled local context wins
- if alias evidence conflicts and no canonical match exists, the workspace is ambiguous and must not be rebound silently

Request-time rule:
- read-oriented requests such as `resume.get`, `decision.explain`, `fallback.get`, and `candidates.list` must not silently create a new workspace
- workspace creation belongs to explicit start/attach flows only

v1 request types:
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

Rules:
- plugin 과 sidecar 는 Sapling-native envelope 로 통신한다
- OpenCode-specific payload shape 는 plugin adapter 내부에만 둔다
- local transport 는 loopback-only local HTTP + JSON 을 기본값으로 한다
- envelope 는 versioned 여야 한다
- `session.start` and workspace-scoped `resume.get` may omit top-level `session_id`
- when the same identity field exists in both envelope and payload, the payload value wins for operation-specific fields and the envelope value remains the transport-level reference
- if duplicated identity fields disagree in a way the operation cannot reconcile, return a typed ambiguity error rather than guessing

### Response / Error Envelope

Success response fields:
- `version`
- `request_id`
- `timestamp`
- `workspace_ref` (nullable when not yet resolved)
- `session_id` (nullable when not yet created or not applicable)
- `type`
- `ok` = `true`
- `payload`

Error response fields:
- `version`
- `request_id`
- `timestamp`
- `workspace_ref` (nullable when unresolved)
- `session_id` (nullable when unavailable)
- `type`
- `ok` = `false`
- `error.code`
- `error.message`
- optional `error.retryable`

Rules:
- `request_id` must be echoed back verbatim
- stable error codes defined per request type populate `error.code`

### v1 Request / Result Payloads

`session.start`
- request payload: optional `workspace_ref`, optional `workspace_attach` (`create_if_missing` | `attach_only`), optional `session_attach` (`new_session` | `reuse_active`)
- result payload: `workspace_ref`, `session_id`, `workspace_created`, `session_created`
- stable errors: `workspace_ambiguous`, `workspace_attach_failed`, `session_start_not_allowed`

Rules:
- if `workspace_attach` is omitted, default is `create_if_missing`
- if `session_attach` is omitted, default is `new_session`
- if `workspace_ref` resolves to an existing workspace, `workspace_created` must be `false`
- if no workspace is found and `workspace_attach=create_if_missing`, a new workspace may be created and `workspace_created` must be `true`
- if no workspace is found and `workspace_attach=attach_only`, return `workspace_attach_failed`
- if `session_attach=reuse_active` and one active session exists for the resolved workspace, return that `session_id`
- if `session_attach=reuse_active` and multiple active sessions exist, select the session with the same deterministic precedence used by the workspace resume-head reducer
- if `session_attach=reuse_active` and no active session exists, create a new session and set `session_created=true`
- if `session_attach=new_session`, always create a new session and set `session_created=true`
- if `session_attach=reuse_active` and an active session is reused, set `session_created=false`
- if `workspace_ref` is omitted, the caller must provide enough host context to derive one deterministic workspace binding or the request fails

`resume.get`
- request payload: `resume_reason`, optional `session_id`
- result payload: `snapshot`, optional `selected_session_id`
- stable errors: `workspace_not_found`, `workspace_ambiguous`, `resume_not_available`, `invalid_resume_reason`, `session_not_found`

Rules:
- if `session_id` is provided, return that session's resume snapshot if available
- if `session_id` is omitted, return the derived workspace resume head for the resolved workspace
- when workspace-head resume is returned, `selected_session_id` must identify the concrete session chosen by the reducer

`fallback.get`
- request payload: optional `status`
- result payload: `items`
- stable errors: `invalid_fallback_filter`

`doctor.get`
- request payload: optional `scope`
- result payload: `db_status`, `config_status`, `bridge_status`, `migration_status`, `ok`
- stable errors: `doctor_not_available`

`session.focus`
- request payload: `workspace_id`, `session_id`, `focused_at`
- result payload: `workspace_id`, `session_id`, `focused`
- stable errors: `workspace_not_found`, `session_not_found`, `focus_not_allowed`

Rules:
- this call updates the foreground-active signal used by the workspace resume-head reducer
- the signal must be durably recorded as both an append-only event and current session metadata

`workspace.pin_primary`
- request payload: `workspace_id`, optional `session_id`, `action` (`set` | `clear`)
- result payload: `workspace_id`, optional `session_id`, `pinned`
- stable errors: `workspace_not_found`, `session_not_found`, `pin_not_allowed`

Rules:
- `action=set` stores workspace-scoped primary-session metadata for the supplied `session_id`
- `action=clear` removes any existing primary-session pin for the workspace
- pin changes must be durably recorded as both an append-only event and current workspace metadata

`decision.explain`
- request payload: `decision_id` or `run_id`
- result payload: `decision_id`, optional `run_id`, `reason_code`, `short_reason`, `matched_rule_ids`, `confidence`
- stable errors: `decision_not_found`, `run_not_found`, `decision_not_explainable`, `run_not_resolved`, `explain_target_required`, `explain_target_conflict`

Rules:
- exactly one of `decision_id` or `run_id` must be provided
- if both are provided, return `explain_target_conflict`
- if neither is provided, return `explain_target_required`

`fallback.respond`
- request payload: `event_id`, `user_action` (`approve` | `reject`)
- result payload: `event_id`, `status`, `next_action`
- stable errors: `fallback_not_found`, `fallback_already_resolved`, `invalid_user_action`

`candidates.list`
- request payload: `status`
- result payload: `items`
- stable errors: `invalid_candidate_filter`

`candidates.review`
- request payload: `candidate_id`, `action` (`promote` | `dismiss` | `defer`), `note`, `revision`
- result payload: `candidate_id`, `new_status`
- stable errors: `candidate_not_found`, `candidate_revision_conflict`, `invalid_candidate_action`

Rules:
- `defer` preserves the current lifecycle state; it does not normalize the candidate to a new status
- therefore `new_status` after `defer` must equal the prior status (`candidate` or `review_pending`)

`checkpoint.create`
- request payload: `reason`, optional `note`
- result payload: `checkpoint_id`, `snapshot_id`
- stable errors: `checkpoint_not_allowed`, `session_not_active`

Rules:
- target `session_id` for `checkpoint.create` comes from the top-level envelope
- if envelope `session_id` is missing, return `session_not_active`
- in concurrent-session cases, checkpointing affects only the addressed session

### Stable Reason Code Families

Routing/fallback/explainability surfaces must use stable reason code families.

- routing: `simple_task_low_risk`, `history_supports_default`, `complexity_requires_escalation`, `host_fallback_required`
- fallback: `tool_unavailable`, `host_capability_missing`, `policy_blocked_direct_execution`, `runtime_unavailable`
- escalation: `architecture_change`, `parallel_research_needed`, `high_risk_change`, `complex_refactor`

## CLI and Config Contract

### CLI v1 Surface

Required CLI commands in v1:
- `sapling start`
- `sapling resume`
- `sapling doctor`
- `sapling explain <run_id>`

Rules:
- `start` creates or attaches a session for a workspace and establishes `workspace_ref`
- `resume` resolves workspace identity and returns the current workspace resume surface
- `doctor` checks bridge, db, config, and migration status
- `explain` returns routing rationale for a recorded decision or for a run that deterministically resolves to one decision
- only `start`/attach flows may create a new workspace record

### Doctor Output Contract

Required doctor result fields:
- `db_status`
- `config_status`
- `bridge_status`
- `migration_status`
- `ok`

Optional:
- `details`
- `warnings`

Rules:
- `doctor` must return structured status, not free-form prose only
- each top-level status is one of `ok`, `warning`, `error`

### Config v1 Surface

Required config files:
- `configs/models.yaml`
- `configs/routing.yaml`
- `configs/verifiers.yaml`
- `configs/memory.yaml`
- `configs/bridges.yaml`

Minimum ownership rules:
- `routing.yaml` owns static configured rule IDs and default threshold overrides
- `memory.yaml` owns writeback/debounce/decay defaults
- `bridges.yaml` owns host/sidecar bridge configuration plus extension contribution descriptors
- `models.yaml` owns provider/model aliases and capabilities available to Sapling
- `verifiers.yaml` owns named verifier bundles and policy hooks

Config load order:
1. built-in defaults
2. user/global Sapling config
3. workspace-local Sapling overrides

Conflict rule:
- nearest explicit workspace override wins over global defaults
- dynamic learned state does not silently rewrite config-owned static rule definitions

## Additional v1 Contract Objects

### `RuntimeHandoff`

v1 status: normative for Grove-mode and bridge handoff payloads.

Required:
- `decision_id`
- `task_id`
- `selected_mode`
- `selected_runtime`
- `session_summary`
- `active_task_spec`
- `relevant_files`
- `workspace_rules`
- `known_pitfalls`
- `desired_outcome`
- `verification_requirements`

Optional:
- `constraints`
- `source_snapshot_id`
- `source_run_id`
- `trace_artifact_refs`

Rules:
- `decision_id` is the unique correlation key for matching Grove handoff, execution, and reconciliation to one routing decision
- if Grove execution is included in the first shipping slice, this object is the normative runtime payload
- if Grove execution is deferred, this object may remain recorded/example-only while Grove stays a routing outcome without executed handoff
- handoff payloads must be replayable from sidecar-owned artifacts without relying on hidden host-only state

### `BridgeCapability`

v1 status: typed contract for host adapter and extension-facing bridge declaration.

Required:
- `bridge_id`
- `host_family`
- `transport`
- `capability_kinds`
- `host_brokered_execution`

Optional:
- `command_refs`
- `hook_refs`
- `agent_refs`
- `skill_refs`
- `mcp_refs`

Rules:
- bridge capability describes what the host adapter can expose, not what it owns durably
- bridge capability cannot redefine routing modes or durable memory ownership

### `ExtensionContribution`

v1 status: typed declaration for host-scoped extension surfaces.

Required:
- `contribution_id`
- `bridge_id`
- `kind`
- `name`
- `enabled`

Optional:
- `entry_ref`
- `allowed_tools`
- `notes`

Rules:
- `kind` is limited in v1 to `command`, `hook`, `agent`, `skill`, or `mcp_server`
- extension contributions remain declarative in v1
- extension contributions must not own memory, routing, growth, or writeback behavior

### `ReplayFixture`

v1 status: typed deterministic fixture for replay and evaluation harnesses.

Required:
- `fixture_id`
- `fixture_type`
- `input_refs`
- `frozen_ids`
- `frozen_timestamps`
- `expected_outputs`

Optional:
- `expected_errors`
- `artifact_refs`

Rules:
- replay fixtures must be deterministic and sidecar-replayable
- replay fixtures may target resume, routing, fallback, handoff, bridge capability, or extension safety behavior

### `ReplayResult`

v1 status: typed outcome record for replay harness execution.

Required:
- `fixture_id`
- `passed`
- `mismatch_count`

Optional:
- `mismatches`
- `artifact_refs`
- `notes`

Rules:
- replay results are append-only evaluation artifacts
- replay failures must be explainable from preserved mismatch data, not prose-only summaries

### `KnowhowRule`

v1 status: typed example contract for durable or probationary learned rules.

Required:
- `id`
- `scope`
- `state`
- `trigger`
- `decision`
- `confidence`
- `evidence_count`
- `source_sessions`

Rules:
- `state` may be `probation`, `durable`, `stale`, or `retired`
- `decision.selected_mode` and `decision.selected_runtime` must align with the routing contract vocabulary
- these rules are growth assets, not direct substitutes for static config-owned routing rules in the first shipping slice

## State Machines

### Session

States:
- `active`
- `blocked_on_user`
- `ended`

Allowed transitions:
- `active -> blocked_on_user` on fallback/escalation approval requirement
- `blocked_on_user -> active` on user response and resumable continuation
- `active -> ended`
- `blocked_on_user -> ended`

v1 note:
- explicit user-acknowledged blocking is **required for fallback**
- escalation approval may be implemented as the same blocking pattern if exposed in v1
- if escalation approval is not surfaced in the first shipping slice, escalation remains internally recorded and `fallback_required` remains the only mandatory user-blocking contract

### Candidate Skill

States:
- `candidate`
- `review_pending`
- `promoted`
- `dismissed`
- `stale`

Rules:
- auto-promotion 금지
- reactivation 은 새 evidence 없이는 허용하지 않는다
- `defer` in review keeps the candidate in `candidate` or `review_pending` without promotion or dismissal
- `defer` does not create a new lifecycle state; it records a review action and preserves reviewability

### Workspace Convention

States:
- `observed`
- `candidate`
- `durable`
- `stale`
- `retired`

Rules:
- explicit confirmation 은 direct durable 허용
- stale 은 reinforce 되면 durable 로 복귀 가능

## Writeback Policy

Sapling v1 은 두 durability class 를 가진다.

### Resume-durable

목적: continuity 와 crash-safe re-entry

Write triggers:
- explicit checkpoint
- task completion
- meaningful task transition
- session end
- debounced dirty flush
- host/plugin shutdown or restart signal
- fallback/escalation resolution

Semantics:
- mostly replace-on-write
- session-local snapshot 과 workspace resume head 는 구분한다

### Learning-durable

목적: future behavior 를 바꾸는 long-horizon state

Write triggers:
- explicit user confirmation
- threshold-crossing candidate creation
- candidate promotion
- candidate dismissal
- fallback approved/rejected
- escalation approved/rejected
- routing threshold crossing
- session-end distillation of strong signals

Semantics:
- durable entities 는 merge
- historical facts 는 append-only

### Ephemeral only

Do not durably write:
- every turn
- speculative routing hints
- low-confidence observations
- transient UI state
- draft explanations
- provisional candidate evidence below threshold

## Replace vs Merge vs Append

Replace-on-write:
- current resume snapshot
- current task summary
- current recommended next steps
- current open question shortlist
- current active file/artifact shortlist
- current blocker summary

Merge:
- workspace conventions
- routing rule statistics
- candidate evidence
- user preference signals
- alias mappings
- confidence records

Append-only:
- session summaries
- checkpoints
- fallback events
- escalation events
- promotion/dismissal events
- explicit confirmations
- evidence records
- audit log

## Memory and Concurrency Policy

### Memory layers

1. session-local ephemeral memory
2. workspace-shared durable memory
3. archived historical memory

Core rule:

> Store broadly, activate narrowly, merge conservatively, and retire aggressively.

### Active memory budget

Resume default surface:
- `task_summary`: max 280 chars before expansion
- `recommended_next_steps`: top 3
- `open_questions`: top 2
- `last_active_files`: top 3
- `last_active_artifacts`: top 2
- `workspace_conventions`: top 2
- `routing_hint`: max 1

Durable active sets:
- active workspace conventions: max 20
- actively applied routing rules: max 10
- visible review candidates: max 10

### Concurrent sessions

Rules:
- each active session owns its own session-local state
- each active session writes its own `session_resume_snapshot`
- shared durable state is updated through append-then-merge reducer flow
- workspace resume head is derived, not naive last-write-wins
- fallback/escalation blocking is session-scoped by default
- durable mutations use optimistic revision checks
- background jobs must be workspace-aware and idempotent

### Workspace Resume Head Reducer

The shared workspace resume head must be derived by deterministic precedence.

Priority order:
1. explicitly pinned primary session
2. most recently foreground-active session
3. most recently checkpointed session
4. most recently updated active session

Rules:
- if multiple sessions remain active, plugin UX must not imply a single thread only
- workspace surface may show one primary resume summary plus an indicator for other active threads
- crash recovery may reuse the latest valid session snapshot only after the above precedence is applied
- primary-session pinning is optional in v1 and, if used, must be stored as workspace-scoped metadata controlled by the plugin/session surface
- if no explicit pin exists, precedence starts at the most recently foreground-active session

Reducer signal ownership:
- foreground-active state must be updated by explicit `session.focus` events
- primary pinning must be updated by an explicit plugin/session control, not inferred silently

## Confidence Thresholds

### WorkspaceConvention
- candidate at `>= 0.60`
- durable at `>= 0.80`
- stale below `0.55` or repeated contradiction

### RoutingRule
- suggestible at `>= 0.70`
- durable at `>= 0.85`
- stale/inactive below `0.60` or repeated contradiction / override

v1 boundary:
- v1 may store static configured rule IDs plus routing statistics before learned routing rule authoring is added
- `matched_rule_ids` may therefore reference configured rules, learned rules, or both, but the implementation plan must treat static configured rule IDs as sufficient for the first shipping slice

### CandidateSkill
- candidate creation at `>= 0.65`
- review priority at `>= 0.75`
- promotion remains user-only regardless of confidence

Simple update defaults:
- successful reinforcement: `+0.08`
- explicit user confirmation: set to at least `0.95`
- contradiction: `-0.15`
- user dismissal: `0.00`
- inactivity decay: `-0.05` per decay interval

## Engineering Defaults

- canonical durable state uses normalized tables
- append-only events preserve auditability and replay
- resume snapshot is a rebuildable read model
- local HTTP + JSON is the v1 adapter transport
- canonical workspace key is Sapling-owned `workspace_id`
- repo fingerprint, path, host ID, remote, and worktree metadata are aliases/evidence only
- resume-critical writes flush synchronously at milestone events
- replay fixtures and golden contract tests are mandatory in v1

## Contract Test Expectations

The v1 contract layer is incomplete unless the following are testable:

- `ResumeSnapshot` serialization and truncation rules
- alias resolution and workspace reattachment behavior
- fallback/escalation blocking and acknowledgment flow
- candidate lifecycle transitions
- routing decision explainability and reason codes
- session-local snapshot vs derived workspace resume head behavior
- idempotent append-then-merge reducer behavior
- bridge capability mismatch reporting
- extension contribution declaration safety checks
- `RuntimeHandoff` replayability from sidecar-owned artifacts
- deterministic replay fixture execution for named fixture classes

## Out of Scope for v1

- auto-promotion of skills
- unconstrained direct sidecar tool execution
- multi-host implementation at launch
- whole-product autoresearch loops
- unbounded active memory surfaces
