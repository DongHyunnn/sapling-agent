# AGENTS.md

## Project Identity

이 저장소는 **Sapling**의 설계 문서와 초기 Python 구현을 함께 담는 저장소다.

> Sapling은 사용자의 작업과 함께 성장하는 지속형 에이전트 시스템이다.

현재 상태는 **spec-first + bootstrap implementation** 이다.
- `sapling-spec-bundle/` 는 설계 근거와 작업 분해를 담는 문서 번들이다.
- `sapling/` 는 현재 동작하는 Python 패키지다.
- `tests/`, `configs/`, `migrations/` 는 계획 문서가 아니라 실제 구현 표면이다.

## Repository Topology

```text
./
├── AGENTS.md
├── MASTER_SPEC.md
├── README.md
├── pyproject.toml
├── configs/               # repo-root runtime policy/config inputs
├── migrations/            # SQLite schema evolution
├── sapling/               # live Python package
├── tests/                 # subsystem-mirrored test suite
└── sapling-spec-bundle/   # design/spec authority bundle
    ├── AGENTS.md
    ├── MASTER_SPEC.md
    ├── README.md
    ├── docs/
    ├── parts/
    └── schemas/
```

## Precedence

- 기본 규칙은 **nearest AGENTS.md wins** 다.
- 루트 `AGENTS.md` 는 저장소 전체 공통 원칙과 루트 수준 경계를 정의한다.
- `sapling-spec-bundle/AGENTS.md` 는 spec bundle 내부 문서 작업 시 우선한다.
- 새 하위 AGENTS 는 부모 내용을 반복하지 말고 **local delta** 만 적는다.

## Mandatory Principles

1. **Growth first**
   - 모든 변경은 “다음 세션의 선택이 더 좋아지는가?” 기준으로 평가한다.
   - free-form 메모보다 재사용 가능한 typed asset 을 우선한다.

2. **Default light, escalate when needed**
   - 기본 경로는 Pi 성격의 경량 실행이다.
   - Grove/OMO 성격의 승격은 명시적 이유가 있을 때만 사용한다.

3. **Persistent memory is core infra**
   - durable state 는 `.sapling/state.db` 와 migration-managed schema 를 통해 관리한다.
   - 장기 상태를 프롬프트 누적으로만 유지하려 하지 않는다.

4. **Config owns defaults**
   - repo-root `configs/*.yaml` 이 기본 정책과 bridge metadata 를 소유한다.
   - 학습 결과가 static config 를 몰래 덮어쓰는 구조를 만들지 않는다.

5. **Explainable routing**
   - runtime/mode 선택 이유는 record 와 explain surface 로 추적 가능해야 한다.

## Read Order

### 구현 작업 전
1. `AGENTS.md`
2. 관련 로컬 `AGENTS.md`
3. `MASTER_SPEC.md`
4. `sapling-spec-bundle/docs/12_v1_contracts.md`
5. `sapling-spec-bundle/docs/13_v1_implementation_plan.md`
6. 관련 `sapling-spec-bundle/parts/*.md`
7. 수정 대상 코드와 해당 테스트

### spec bundle 편집 전
1. 가장 가까운 `sapling-spec-bundle/**/AGENTS.md`
2. 관련 `parts/*.md`
3. 관련 `docs/*.md`

## Where To Look

| Task | Location | Notes |
|---|---|---|
| 제품 정체성 / 목표 / 구현 순서 | `MASTER_SPEC.md` | 루트와 번들 미러 동일 |
| 구현 코드 진입점 | `sapling/cli.py`, `sapling/api/server.py` | CLI + sidecar HTTP surface |
| config 로드 / 정적 정책 | `sapling/config/loader.py`, `configs/*.yaml` | repo-root YAML 을 stem-key 로 로드 |
| DB bootstrap / migrations | `sapling/storage/db.py`, `sapling/storage/migrate.py`, `migrations/*.sql` | SQLite + schema_migrations |
| 저장소 façade | `sapling/storage/repositories/__init__.py` | persistence entry hub |
| 라우팅 / explain | `sapling/core/policy/` | scoring, selection, explanation |
| session / resume | `sapling/core/sessions/`, `sapling/core/resume/` | workspace resume surface |
| bridge capability | `sapling/bridges/gateway_bridge/` | host-brokered bridge metadata |
| 실제 테스트 스타일 | `tests/` | subsystem 별 `unittest` + tempdir 패턴 |
| 설계 근거 / 계약 | `sapling-spec-bundle/docs/12_v1_contracts.md` | v1 contract layer |
| 구현 slice / 순서 | `sapling-spec-bundle/docs/13_v1_implementation_plan.md`, `sapling-spec-bundle/parts/` | work breakdown |

## Working Rules

- 구현 전에 관련 spec 과 해당 코드/테스트를 **둘 다** 읽는다.
- 루트 문서가 오래되었을 수 있으니, 현재 repo reality 는 실제 파일 트리를 기준으로 판단한다.
- 설정과 정책은 가능한 한 `configs/*.yaml` 에 둔다.
- migration 이 필요한 storage 변경은 SQL 과 repository/test 를 함께 갱신한다.
- CLI/API contract 변경 시 handler/protocol/test 를 함께 맞춘다.
- typed structure 예시는 prose 로 흐리지 말고 유지한다.

## Current Repo Reality

- 이 저장소에는 이미 구현 코드가 있다: `sapling/` Python 패키지, CLI, sidecar server, storage/repository layer.
- 테스트도 이미 있다: `tests/` 아래 `api`, `bridges`, `cli`, `config`, `core`, `evals`, `storage` 로 나뉜다.
- repo-managed CI 는 아직 없다. `.github/workflows/`, `tox`, `nox`, `Makefile` 은 없다.
- packaging 은 아직 source-checkout 중심이다. runtime 이 repo-root `configs/` 와 `migrations/` 를 직접 읽는다.
- `sapling-spec-bundle/` 문서에 나오는 일부 경로(`apps/`, `skills/`, `prompts/`, 일부 runtime tree)는 아직 목표 구조일 수 있다. 현재 구현과 문서를 혼동하지 않는다.

## Commands That Actually Exist

```bash
python -m pip install -e .
python -m pytest
sapling start --workspace <path>
sapling resume --workspace <path>
sapling doctor --workspace <path>
python -m sapling.api.server --workspace-root <path>
```

## Anti-Patterns Here

- 문서의 planned surface 를 현재 구현 사실처럼 쓰기
- `configs/`, `migrations/`, `tests/` 를 아직 없는 구조로 취급하기
- bridge/extension 이 memory, routing, growth ownership 을 가져가게 만들기
- learned state 로 static config 를 암묵적으로 덮어쓰기
- typed contract / replay artifact / schema example 을 prose 로 바꾸기
- spec 문서만 보고 구현을 추정하고 실제 코드/테스트를 읽지 않기

## Non-goals for Early MVP

- 완전 자동 자율 코딩 에이전트
- 복수 사용자/조직 권한 관리
- 범용 SaaS 멀티테넌시
- 완성형 GUI 제품
