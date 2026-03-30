# AGENTS.md

## Scope

이 파일은 `sapling-spec-bundle/parts/` 아래 파트 문서에만 적용된다.

## Role of `parts/`

- `parts/` 는 설명용 문서 모음이 아니라 **구현 작업 패키지 집합** 이다.
- 각 파일은 구현 순서와 경계를 고정하는 normative slice 로 다룬다.
- 현재 파트들은 메모리, Pi runtime, Grove escalation, policy/growth, context/branches, storage/search, interfaces/gateway, eval/security/ops 로 분해되어 있다.

## Required Shape

모든 파트 문서는 아래 3개 섹션을 유지한다.

1. `## Goal`
2. `## Deliverables`
3. `## Acceptance criteria`

- 새 파트를 추가하거나 수정할 때도 이 구조를 유지한다.
- 구현 후보 파일 경로는 `Deliverables` 에, 검증 가능한 종료 조건은 `Acceptance criteria` 에 둔다.

## Local Rules

- 각 파트는 **하나의 책임 경계** 만 다룬다.
- 다른 파트의 책임을 끌어오지 말고, 필요하면 참조만 추가한다.
- `Deliverables` 는 미래 구현 파일을 제안할 수 있지만, 현재 저장소에 존재하는 것처럼 쓰지 않는다.
- `Acceptance criteria` 는 검증 가능해야 하며, 모호한 비전 문장보다 관찰 가능한 결과를 선호한다.
- 구현 순서가 바뀌면 여러 파트를 함께 검토해 용어와 의존 순서를 맞춘다.

## Cross-Part Consistency

- 공통 용어는 `MASTER_SPEC.md` 와 `docs/05_data_architecture.md` 의 정의를 따른다.
- 라우팅 관련 파트는 `docs/04_runtime_routing.md` 의 Seed / Sapling / Grove 모드를 벗어나지 않는다.
- 운영/보안 관련 파트는 `docs/09_eval_and_ops.md` 와 `docs/10_risks_and_licenses.md` 의 guardrail 을 유지한다.
- AGENTS / canopy / branch 관련 파트는 typed structure 와 bounded context 원칙을 유지한다.

## When Editing a Part

- 먼저 인접 파트와 관련 `docs/*.md` 를 읽고 용어 충돌이 없는지 확인한다.
- Goal 을 바꾸면 Deliverables 와 Acceptance criteria 도 함께 갱신한다.
- Acceptance criteria 에 없는 요구를 Deliverables 에만 숨기지 않는다.

## Anti-Patterns Here

- Goal 없이 파일 경로만 나열하기
- Acceptance criteria 를 테스트 불가능한 추상 문장으로 쓰기
- 파트 간 책임 경계를 흐리게 만들기
- 계획된 구현 경로를 현재 사실처럼 단정하기
