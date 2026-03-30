# AGENTS.md

## Project Identity

이 저장소는 **Sapling** 프로젝트를 위한 설계 및 구현 저장소다.

> Sapling은 사용자의 작업과 함께 성장하는 지속형 에이전트 시스템이다.

현재 저장소는 구현 코드보다 **명세와 작업 분해 문서가 중심인 spec-first repo** 다.

## Repository Topology

```text
./
├── AGENTS.md
├── MASTER_SPEC.md
├── README.md
└── sapling-spec-bundle/
    ├── AGENTS.md
    ├── MASTER_SPEC.md
    ├── README.md
    ├── docs/
    ├── parts/
    └── schemas/
```

- 루트와 `sapling-spec-bundle/` 의 `AGENTS.md`, `MASTER_SPEC.md`, `README.md` 는 현재 동일한 미러 사본이다.
- 실제 중첩 경계는 `sapling-spec-bundle/` 아래에서 시작된다.

## Precedence

- 기본 규칙은 **nearest AGENTS.md wins** 다.
- 루트 `AGENTS.md` 는 저장소 전체 공통 원칙과 작업 순서를 정의한다.
- `sapling-spec-bundle/AGENTS.md` 는 번들 내부 작업 시 적용되는 로컬 규칙을 추가한다.
- 더 깊은 하위 규칙은 부모 내용을 반복하지 말고 **local delta** 만 적는다.

## Mandatory Principles

1. **Growth first**
   - 모든 설계는 "다음 세션에서 더 나은 선택을 하게 만드는가?"를 기준으로 평가한다.
   - 단순 기능 추가보다 학습 경로를 우선한다.

2. **Default light, escalate when needed**
   - 기본 경량 경로는 Pi 계열 런타임을 사용한다.
   - 복잡도, 리스크, 병렬성 요구가 높을 때만 OMO 계열 멀티에이전트 실행으로 승격한다.

3. **Persistent memory is core infra**
   - 사용자 선호, 프로젝트 규칙, 이전 세션 핵심 상태는 반드시 보존 가능한 구조화 스토리지에 저장한다.
   - 프롬프트에 큰 텍스트를 누적하는 방식만으로 상태를 유지하지 않는다.

4. **Clean interfaces between layers**
   - Core, runtime, orchestration, storage, learning 계층을 명확히 분리한다.
   - OMO에서 가져오는 아이디어와 Pi/Hermes 계열 영감을 분리하여 구현한다.

5. **Explainable routing**
   - 어떤 런타임/스킬/검증기를 선택했는지 이유를 항상 로그로 남긴다.

## Read Order

1. `MASTER_SPEC.md`
2. `AGENTS.md`
3. `sapling-spec-bundle/docs/11_ai_agent_bootstrap.md`
4. 관련 `sapling-spec-bundle/parts/*.md`

## Where To Look

| Task | Location | Notes |
|---|---|---|
| 제품 정체성, 목표, 구현 순서 | `MASTER_SPEC.md` | 루트/번들 미러 동일 |
| 작업 원칙, 금지사항 | `AGENTS.md` | 저장소 전역 기본 규칙 |
| 빠른 온보딩, 핵심 용어 | `README.md` | Roots/Rings/Branches/Canopy 용어집 |
| 세부 설계 문서 | `sapling-spec-bundle/docs/` | 아키텍처, 라우팅, 데이터, 운영 |
| 구현 파트 분해 | `sapling-spec-bundle/parts/` | Goal / Deliverables / Acceptance criteria |
| typed 예시 계약 | `sapling-spec-bundle/schemas/` | policy/handoff/knowhow JSON 예시 |

## Working Rules

- 구현 전에는 먼저 `MASTER_SPEC.md` 와 관련 `parts/*.md` 를 읽는다.
- 구현 우선순위는 문서에 적힌 순서를 따른다.
  1. 데이터 모델
  2. 인터페이스 계약
  3. 최소 실행 루프
  4. 평가/관측성
- 일회성 해킹보다 재사용 가능한 구조를 우선한다.
- 설정과 정책은 코드에 하드코딩하지 말고 가능한 한 구성 파일로 분리한다.
- 장기 상태와 성장 결과는 free-form 텍스트가 아니라 가능한 한 typed structure 로 남긴다.

## Current Repo Reality

- 현재 저장소에는 구현 코드, 테스트 하네스, CI 설정이 없다.
- 문서에 나오는 `sapling/`, `apps/`, `configs/`, `tests/`, `migrations/` 는 **계획된 구조** 다.
- 문서에 적힌 CLI와 config 파일 이름은 **계획된 인터페이스** 이며 아직 구현된 명령으로 취급하면 안 된다.

## Non-goals for Early MVP

- 완전 자동 자율 코딩 에이전트
- 복수 사용자/조직 권한 관리
- 범용 SaaS 멀티테넌시
- 완성형 GUI 제품
