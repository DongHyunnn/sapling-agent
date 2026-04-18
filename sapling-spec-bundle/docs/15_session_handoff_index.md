# 15. Session Handoff Index

## Purpose

이 문서는 post-review 실행 계획을 여러 agent session 에게 나눠 줄 때 사용하는 **coordination index** 다.

중요한 원칙:
- Session A/B/C/D 는 새로운 아키텍처 권한이 아니라 **execution packaging** 이다.
- authoritative source 는 계속 `docs/12_v1_contracts.md`, `docs/13_v1_implementation_plan.md`, 관련 `parts/*.md` 다.
- 각 session 은 자기 문서 하나를 직접 읽고 실행할 수 있어야 한다.
- 이 문서는 dependency 와 read order 를 안내할 뿐, 자체적으로 새로운 acceptance criteria 나 구현 순서를 발명하지 않는다.

## Read order

모든 session 은 아래 순서로 읽는다.

1. 루트 `AGENTS.md`
2. `sapling-spec-bundle/AGENTS.md`
3. 가장 가까운 로컬 `AGENTS.md` (`docs/AGENTS.md` 또는 `parts/AGENTS.md`)
4. `MASTER_SPEC.md`
5. `sapling-spec-bundle/docs/12_v1_contracts.md`
6. `sapling-spec-bundle/docs/13_v1_implementation_plan.md`
7. 이 문서
8. 자신에게 배정된 session part 문서

## Session packages

| Session | File | Primary role |
|---|---|---|
| A | `parts/part_09_session_a_execution_loop.md` | one real user-facing execution loop |
| B | `parts/part_10_session_b_operational_hardening.md` | SQLite/doctor/replay/CI hardening |
| C | `parts/part_11_session_c_docs_alignment.md` | shipped vs planned docs alignment |
| D | `parts/part_12_session_d_growth_feedback_loop.md` | outcome-driven growth loop |

## Dependency interpretation notes

아래 내용은 `docs/13_v1_implementation_plan.md` 를 대체하는 새 roadmap 이 아니라, 이번 session packaging 을 안전하게 읽기 위한 해석 규칙이다.

- **Session A is the lead path.**
  - Sapling은 아직 user-facing task execution loop 가 없으므로, A 가 먼저 하나의 얇은 실제 실행 경로를 닫아야 한다.

- **Session B can start early, but not finish the whole job before A stabilizes.**
  - WAL / busy retry / CI / doctor hardening 은 먼저 가능하다.
  - 그러나 workflow-level replay / recovery / end-to-end verification 은 A 의 run/result/event shape 가 안정된 뒤에 고정한다.

- **Session C is parallel but cannot redefine authority.**
  - 문서는 현재 shipped reality 를 반영해야 한다.
  - 단, Session C 가 제품 방향이나 acceptance criteria 를 새로 만들면 안 된다.

- **Session D is downstream of A.**
  - 실제 outcome signal 이 없는 상태에서 growth loop 를 확장하면 stub 위에 stub 을 얹는 셈이 된다.
  - 따라서 D 는 A 의 execution result surface 와 event shape 를 전제로 한다.

## Boundary rules

- Session A 와 D 는 둘 다 `routing` 을 건드릴 수 있지만, 역할이 다르다.
  - A: routing/fallback/explain 의 **execution-facing path**
  - D: learned signal 을 routing 이 **consume** 하게 만드는 growth path

- Session A 와 B 는 둘 다 `doctor` / `observability` 와 닿을 수 있다.
  - A: user-facing contract exposure 가 필요할 때만
  - B: structured verification, replay, recovery, ops hardening

- storage contract 는 병렬로 난사하지 않는다.
  - session 간 schema/repository 변화가 필요하면 handoff note 를 남기고, 한 번에 하나의 owner 만 변경한다.

## Grove rule

이번 배치에서 Grove/OMO 는 primary target 이 아니다.

- recorded Grove routing outcome 은 허용된다.
- executed Grove path 는 optional 이며, 어떤 session 도 이를 이미 shipped behavior 로 가정하면 안 된다.

## Handoff requirement

각 session 은 종료 시 최소한 아래를 남긴다.

- changed files
- tests added or updated
- unresolved dependency for next session
- contract or event-shape decisions
- explicit out-of-scope items left untouched

## Use of this index

- Session 간 dependency, handoff, boundary 만 여기서 확인한다.
- subsystem scope 와 acceptance criteria 는 각 `parts/part_09` ~ `part_12` 와 기존 `docs/12`, `docs/13` 에서 확인한다.
- 이 문서는 새 제품 계획 문서가 아니라, 여러 agent session 이 충돌 없이 같은 authoritative sources 를 읽게 하기 위한 coordinator note 다.
