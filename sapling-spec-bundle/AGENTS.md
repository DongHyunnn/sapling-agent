# AGENTS.md

## Scope

이 파일은 `sapling-spec-bundle/` 아래 작업에만 적용된다.

- 이 디렉터리는 Sapling의 **실제 작업용 spec bundle** 이다.
- 루트의 `AGENTS.md`, `MASTER_SPEC.md`, `README.md` 와 미러 관계이지만, **번들 내부를 수정할 때는 이 하위 트리가 우선 기준** 이다.
- 외부 참고 자료보다 이 번들 안의 문서를 먼저 따른다.

## Local Authority

- 번들 내부에서 설계 판단이 필요하면 아래 우선순위를 따른다.
  1. 해당 파트 문서 (`parts/*.md`)
  2. 해당 주제 문서 (`docs/*.md`)
  3. `MASTER_SPEC.md`
  4. 이 `AGENTS.md`
  5. 루트 미러 문서
- 루트와 번들 미러가 충돌하면, 번들 내부 작업에서는 **가장 가까운 번들 문서** 를 기준으로 본다.

## What This Bundle Contains

```text
sapling-spec-bundle/
├── docs/      # 주제별 설계 설명과 운영/아키텍처 명세
├── parts/     # 구현 순서에 맞춘 작업 패키지
└── schemas/   # typed contract example
```

## Bundle-Specific Rules

- 이 번들은 코드 저장소가 아니라 **설계 근거 저장소** 처럼 다룬다.
- 문서에 적힌 미래 경로(`sapling/core/...`, `apps/...`, `configs/...`)는 현재 구현이 아니라 **목표 구조** 다.
- 문서 편집 시 중복 설명을 늘리기보다, 가장 가까운 문서에만 세부 규칙을 두고 나머지는 참조로 연결한다.
- `docs/` 는 설명적 설계, `parts/` 는 실행 가능한 작업 분해라는 역할 구분을 유지한다.
- `schemas/` 예시는 typed structure 스타일을 보여주는 계약 예시이므로 자유 서술형으로 바꾸지 않는다.

## Where To Look

| Need | Location | Notes |
|---|---|---|
| 전체 시스템 정체성 | `MASTER_SPEC.md` | 목표, 비목표, 구현 순서 |
| 시스템 레이어 | `docs/03_architecture.md` | interfaces → core → runtime → tools → learning → storage |
| 라우팅/승격 정책 | `docs/04_runtime_routing.md` | Seed / Sapling / Grove |
| 기억/데이터 모델 | `docs/05_data_architecture.md` | Roots / Rings / Canopy / Branches |
| 목표 repo 구조 | `docs/06_repo_architecture.md` | 아직 구현되지 않은 계획 구조 |
| CLI/config 계약 | `docs/07_api_and_config.md` | planned API, CLI, YAML config |
| 실행 파트 분해 | `parts/` | 구현 우선순위별 deliverables |
| typed 예시 payload | `schemas/` | policy decision, handoff, knowhow rule |

## Editing Guidance

- 새 문서를 추가할 때는 기존 numbered docs / part numbering 체계를 존중한다.
- `docs/` 에서는 개념, 경계, 운영 규칙을 설명한다.
- `parts/` 에서는 반드시 `Goal`, `Deliverables`, `Acceptance criteria` 구조를 유지한다.
- 문서에 적힌 명령이나 파일 경로는 구현 여부가 확인되기 전까지 planned surface 로 표현한다.

## Anti-Patterns Here

- 루트 미러 내용을 그대로 다시 풀어 쓰기
- 설명 문서와 작업 분해 문서의 역할을 섞기
- typed schema 예시를 자유 형식 prose로 대체하기
- 아직 없는 구현 구조를 현재 사실처럼 서술하기
