# 14. External Adversarial Review Synthesis

## Purpose

이 문서는 외부에서 받은 적대적 리뷰를 **원문 그대로 채택하지 않고**, 현재 저장소 기준으로 검증된 신호와 후속 우선순위를 정리하기 위한 요약 노트다.

정리 원칙:
- 외부 리뷰의 문제 제기는 보존한다.
- 그러나 현재 코드/문서가 실제로 보여주는 것과 분리해서 기록한다.
- 제안(recommendation)과 검증된 현재 상태(observation)를 섞지 않는다.

## Review Context

외부 리뷰의 핵심 요지는 다음과 같았다.

1. Sapling은 plumbing 은 꽤 쌓였지만 실제 실행 엔진이 없다.
2. learning / growth loop 가 제품 정체성에 비해 너무 얕다.
3. infra 가 core execution 보다 앞서 있다.
4. end-to-end 검증과 CI 가 부족하다.
5. SQLite concurrency hardening 이 부족하다.
6. bridge 와 spec-code alignment 가 아직 모호하다.

이 문서는 위 문제 제기를 현재 repo reality 에 맞춰 다시 분류한다.

## What The Review Correctly Identifies

### 1. Pi 실행 경로는 아직 실제 작업을 수행하지 않는다.

현재 `sapling/core/runtime/pi_runtime.py` 는 bridge capability 를 검증하고 runtime run 을 `succeeded` 로 완료 처리하지만, 실제 모델 호출이나 tool execution 을 수행하지 않는다.

관련 구현:
- `sapling/core/runtime/pi_runtime.py`
- `sapling/bridges/gateway_bridge/client.py`
- `sapling/configs/models.yaml` 는 없고 실제 파일은 repo-root `configs/models.yaml`

즉 현재 repo 에는 routing / run recording / explain lookup 은 있지만, **실제 “Do” 단계의 주 실행 엔진은 아직 얇다**.

### 2. Growth loop 는 bootstrap 수준에 머물러 있다.

Sapling의 제품 thesis 는 `Do → Distill → Grow` 이다 (`MASTER_SPEC.md`). 하지만 현재 구현은 다음 정도에서 멈춰 있다.

- `sapling/core/learning/rule_miner.py` 는 고정된 candidate payload 를 반환하는 stub 성격이 강하다.
- `sapling/core/learning/distill.py` 는 fallback approval 2회 이상이라는 매우 좁은 trigger 에서만 candidate 를 만든다.
- `sapling/core/memory/roots_store.py`, `sapling/core/memory/rings_store.py` 는 읽기 surface 중심이다.
- `sapling/core/policy/router.py` 의 `matched_rule_ids` 는 현재 `configs/routing.yaml` 의 정적 rule id 만 반영하며, 기본 config 는 비어 있다.

따라서 학습이 완전히 없는 것은 아니지만, **라우팅 개선이나 convention accumulation 을 실질적으로 입증할 수준은 아니다**.

### 3. User-facing end-to-end task loop 는 아직 없다.

현재 구현은 다음을 이미 갖고 있다.

- session start / resume surface
- canopy compilation
- routing decision recording
- runtime run recording
- explain / fallback / candidate review surface

하지만 아직 **user input → model/tool execution → outcome capture → next run improvement** 를 하나의 실제 경로로 연결하는 **user-facing command / API surface** 는 없다.

주의할 점은, 내부적으로는 route→run 경로 자체가 완전히 없는 것은 아니라는 점이다. `sapling/core/policy/router.py` 와 `sapling/core/runtime/pi_runtime.py` 를 직접 호출하는 최소 internal/test path 는 존재한다. 다만 이것이 아직 CLI/API 수준의 실제 사용자 workflow 로 닫혀 있지 않다.

관련 구현:
- `sapling/cli.py`
- `sapling/api/server.py`
- `sapling/api/handlers.py`
- `sapling/core/policy/router.py`

### 4. Repo-managed CI 는 없고, workflow-level end-to-end integration 검증은 아직 얇다.

현재 repo 는 다수의 subsystem 테스트를 가지고 있다. 그리고 그중 일부는 HTTP roundtrip, CLI smoke, replay fixture 같은 integration 성격도 가진다. 다만 여전히 중심은 repository roundtrip, typed envelope, reducer determinism, replay fixture, bridge capability 같은 **infrastructure slice** 에 가깝다.

현재 특히 부족한 것:
- 하나의 실제 user workflow 를 끝까지 검증하는 integration test
- repo-managed CI (`.github/workflows/`, `tox`, `nox`, `Makefile` 부재)

관련 위치:
- `tests/`
- `AGENTS.md`

### 5. SQLite hardening 은 아직 bootstrap 수준이다.

`sapling/storage/db.py` 는 foreign key 만 켠다.

현재 확인되는 사실:
- `PRAGMA foreign_keys = ON` 은 있다.
- WAL mode 설정은 없다.
- busy retry / backoff 처리도 없다.

따라서 concurrent session 을 강하게 내세우기 전에, **SQLite operational hardening 이 더 필요하다** 는 외부 지적은 유효하다.

### 6. 일부 spec / docs 는 현재 구현보다 앞서 있고, spec-first repo 특성상 planned surface 도 함께 존재한다.

현재 저장소에는 실제 구현이 이미 있지만, 일부 문서는 여전히 future tree 나 target layout 을 설명한다.

대표 위치:
- `sapling-spec-bundle/docs/06_repo_architecture.md`
- `sapling-spec-bundle/docs/11_ai_agent_bootstrap.md`
- `sapling-spec-bundle/docs/13_v1_implementation_plan.md`

이는 spec-first 저장소에서는 어느 정도 의도된 구조이기도 하다. 다만 현재 구현이 이미 존재하는 만큼, “planned surface” 와 “shipped implementation” 을 계속 분리해서 읽어야 한다.

## Where The Review Overstates Or Needs Scope

### 1. 현재 저장소의 목표는 이미 full autonomous agent 로 고정되어 있지 않다.

`sapling-spec-bundle/docs/13_v1_implementation_plan.md` 는 v1 을 **resume-first persistent coding companion** 으로 정의한다. 즉 현재 저장소는 처음부터 “완성형 autonomous coding agent” 를 당장 shipping 하는 계획으로만 읽으면 안 된다.

따라서 외부 리뷰의 “엔진이 전혀 없다”는 비판은 방향은 맞지만, **현재 v1 scope 가 일부 foundation-heavy 한 것은 문서상 의도된 측면도 있다**.

### 2. Grove/OMO 는 완전한 현재 기능이 아니라 일부러 deferred 가능한 surface 다.

`docs/12_v1_contracts.md` 와 `docs/13_v1_implementation_plan.md` 는 Grove execution 이 첫 shipping slice 에서 deferred 될 수 있음을 명시한다. 또한 현재 repo 에도 handoff payload scaffold 와 replay validation surface 는 있다. 따라서 Grove path 가 실제 실행보다는 recorded / validated outcome 중심인 것은 gap 이지만, 문서와 정면 충돌하는 구현이라고 보기는 어렵다.

### 3. Concurrency handling 이 완전히 없는 것은 아니다.

외부 리뷰는 concurrency 를 거의 전무한 것처럼 보지만, 다음은 이미 있다.

- deterministic workspace resume head reducer
- candidate review revision conflict surface
- append-only events
- replay fixtures for deterministic checks

따라서 더 정확한 표현은 **“concurrency semantics are partially modeled but operational hardening and stress coverage are 부족하다”** 이다.

## Candidate Priority Implications

외부 리뷰를 그대로 채택하기보다, 현재 저장소 기준으로 **검토할 가치가 큰 우선순위 후보** 를 정리하면 다음과 같다.

이 절은 `docs/13_v1_implementation_plan.md` 를 대체하는 새 공식 roadmap 이 아니라, 외부 리뷰를 읽고 난 뒤 현재 gap 을 어디서 먼저 줄일지 보기 위한 정리다.

### P0 — One real execution loop

- 실제 task input 을 받아 Pi path 를 통해 최소 1개의 real execution 을 수행
- model/tool execution 결과를 runtime run / events 에 기록
- 다음 resume / explain surface 에 의미 있게 반영

### P1 — Narrow learning 을 actual feedback loop 로 확장

- outcome observation path 추가
- `rule_miner.py` stub 제거
- distill trigger 를 fallback approval 외의 실제 outcome signal 로 확장
- router 에 learned rule 적용 경로 연결

### P2 — Operational hardening

- SQLite WAL / busy retry
- CI 기본선 (`pytest` 중심)
- end-to-end workflow integration tests
- crash / recovery / concurrent session stress checks

### P3 — Spec / docs reconciliation

- shipped surface 와 planned surface 를 문서에서 더 분명히 분리
- bootstrap 문서를 현재 repo reality 에 맞게 업데이트

## Recommendations We Did Not Auto-Adopt

외부 리뷰에는 유용한 제안이 많지만, 아래는 **즉시 채택된 결정이 아니다**.

- Grove/OMO path 를 즉시 제거하자는 제안
- reducer 를 단순 last-session 방식으로 되돌리자는 제안
- spec structure 를 대대적으로 재편하자는 제안

이들은 가능한 옵션이지만, 현재 문서와 테스트가 이미 reducer determinism / handoff contract / routing surface 를 일부 전제로 하고 있으므로 별도 판단이 필요하다.

## Bottom Line

외부 리뷰의 가장 중요한 신호는 대체로 유효하다.

> 현재 Sapling은 foundation 과 meta-system 은 꽤 쌓였지만, 실제 “Do” engine 과 feedback loop 는 아직 얇다.

하지만 현재 저장소를 평가할 때는 다음을 함께 봐야 한다.

- 이것은 이미 일부 foundation 이 올라온 **bootstrap implementation** 이다.
- v1 plan 은 full autonomous agent 가 아니라 **resume-first companion** 쪽에 더 가깝다.
- 따라서 현재 gap 은 “아무것도 없음”이 아니라 **execution loop 와 learning loop 를 foundation 위에 실제로 닫아야 하는 단계** 로 이해하는 것이 맞다.
