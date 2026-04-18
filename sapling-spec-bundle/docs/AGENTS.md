# AGENTS.md

## Scope

이 파일은 `sapling-spec-bundle/docs/` 아래 설명형 설계 문서에만 적용된다.

## Role of `docs/`

- `docs/` 는 구현 todo list 가 아니라 아키텍처, 계약, 운영 규칙을 설명하는 설계 문서 층이다.
- `parts/` 처럼 slice 실행 계획을 직접 소유하지 않는다.

## Local Rules

- 개념, 경계, 책임, 운영 규칙을 설명한다.
- 구현 순서나 완료 조건이 핵심이면 `parts/` 로 보내고, 여기서는 배경과 계약을 유지한다.
- 미래 경로를 언급할 때는 planned surface 임을 분명히 한다.
- numbered docs 체계와 기존 용어(Seed / Sapling / Grove, Roots / Rings / Canopy / Branches)를 유지한다.

## Where To Look

| Need | Location | Notes |
|---|---|---|
| 시스템 레이어 | `03_architecture.md` | interfaces → core → runtime → storage |
| 라우팅 정책 | `04_runtime_routing.md` | Seed / Sapling / Grove |
| 데이터 모델 | `05_data_architecture.md` | Roots / Rings / Canopy / Branches |
| repo 목표 구조 | `06_repo_architecture.md` | planned tree, current fact 아님 |
| API/config 계약 | `07_api_and_config.md` | bridge / config ownership |
| 운영 / eval | `09_eval_and_ops.md` | replay, observability, ops guardrails |
| v1 contracts | `12_v1_contracts.md` | typed request/response, reducer, doctor |
| v1 implementation order | `13_v1_implementation_plan.md` | slice sequencing |

## Anti-Patterns Here

- `parts/` 에 있어야 할 deliverables/checklist 를 여기서 대신 관리하기
- planned repo layout 을 현재 구현 사실처럼 쓰기
- typed contract 예시를 자유 prose 로 약화하기
- 같은 설명을 여러 numbered docs 에 중복 복사하기
