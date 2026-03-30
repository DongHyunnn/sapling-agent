# MASTER_SPEC.md

## 1. Executive Summary

Sapling은 **성장형 에이전트 시스템**이다.

처음에는 가벼운 기본 런타임으로 사용자 요청을 처리한다. 그러나 작업을 반복하면서 다음을 학습한다.

- 사용자의 표현 방식과 선호
- 프로젝트/리포의 규칙과 암묵지
- 어떤 유형의 작업에 어떤 런타임/스킬/검증 조합이 잘 먹히는지
- 어떤 실패가 반복되는지와 그 예방책

이 학습 결과를 구조화된 규칙과 스킬로 축적함으로써, Sapling은 시간이 지날수록 더 적절한 결정을 내리는 시스템이 된다.

## 2. Design Premise

Sapling은 세 가지 외부 설계 축을 참조한다.

### 2.1 Hermes-inspired Continuity Kernel
- 장기 기억
- 세션 계승
- AGENTS.md / 프로젝트 규칙 결합
- hot/warm/cold memory
- session lineage
- 검색 가능한 과거 작업 기록

### 2.2 Pi-inspired Default Runtime
- 기본 작업의 빠른 처리
- 최소한의 예측 가능한 도구셋
- 가벼운 read / write / edit / bash 중심 실행
- RPC 또는 SDK 기반 임베딩 가능 구조

### 2.3 OMO-inspired Escalation Tier
- 복잡한 계획 수립
- 멀티에이전트 오케스트레이션
- 병렬 조사/구현/검증
- safe edit, LSP/AST, background agents
- deep refactor / architecture / hard debugging

## 3. Product Thesis

Sapling의 차별점은 단순 멀티에이전트가 아니다.

> "작업을 끝내는 것"에서 멈추지 않고, 그 과정에서 얻은 패턴을 다음 작업의 더 좋은 선택으로 연결한다.

즉 Sapling은 다음 세 가지를 한다.

1. **Do**: 현재 작업을 수행한다.
2. **Distill**: 결과를 스킬/정책/프로파일 업데이트로 증류한다.
3. **Grow**: 이후 유사 작업에서 더 나은 초기 선택을 한다.

## 4. System Identity

### Tagline
**Sapling — a persistent agent that grows with your work**

### Metaphor Mapping
- Roots: 장기 기억, 사용자/워크스페이스 프로파일
- Rings: 세션 기록과 성장 이력
- Branches: 스킬, 워크플로우, 전략 분기
- Canopy: 현재 세션 활성 컨텍스트
- Prune: 오래된 규칙/과한 문맥 정리
- Graft: 외부 런타임/툴/에이전트 접합
- Grove Mode: 고난도 멀티에이전트 실행 모드

## 5. Primary Goals

1. 기본 작업을 가볍고 안정적으로 수행한다.
2. 세션을 넘어 기억과 프로젝트 맥락을 유지한다.
3. 작업 결과를 구조화된 성장 자산으로 축적한다.
4. 복잡한 작업에서는 멀티에이전트로 승격한다.
5. 의사결정과 라우팅을 설명 가능하게 만든다.

## 6. Non-goals (MVP)

- 완성형 상용 SaaS
- 모든 IDE/에이전트와 즉시 호환
- 완전 무인 운영
- 조직 규모의 권한/감사 시스템
- 완전한 자동 코드 리뷰 대체

## 7. User Stories

### Solo Engineer
- 사용자는 간단한 파일 수정이나 리드미 작성은 가볍게 처리하고 싶다.
- Sapling은 기본적으로 경량 runtime으로 응답한다.
- 이후 같은 리포에서 작업할수록 프로젝트 규칙과 사용자의 선호를 더 잘 반영한다.

### Research Engineer
- 사용자는 긴 컨텍스트와 복합적인 설계 논의를 자주 한다.
- Sapling은 세션 요약과 lineage를 통해 이전 맥락을 복원한다.
- 고난도 분석은 Grove Mode로 승격해 여러 전문 에이전트를 동원한다.

### Internal Team
- 내부 사용자는 공통 리포와 스킬을 공유하되, 개인별 선호도 유지하고 싶다.
- Sapling은 workspace-level 규칙과 user-level 프로파일을 분리해 관리한다.

## 8. Success Criteria

### Functional
- 세션 종료 후 재개 시 최소 80% 이상의 핵심 컨텍스트 자동 복원
- 경량 모드와 승격 모드 간 라우팅이 명시적 정책과 로그로 추적 가능
- 작업 완료 후 메모리/규칙/스킬 업데이트 루프가 최소 1회 이상 발생
- 프로젝트 규칙과 사용자 규칙을 함께 반영한 컨텍스트 주입 가능

### Quality
- 단순 작업에서 과도한 plan-first 실행을 줄임
- 복잡한 작업에서 실패율을 줄이기 위해 verifier와 escalation이 작동
- 오래된 규칙은 prune 정책으로 정리됨

### Learning
- 10회 이상의 유사 작업 이후 라우팅 정책 정확도 개선이 관찰됨
- 생성된 know-how rule 중 의미 있는 재사용률이 측정됨

## 9. High-Level Architecture

```text
User / API / CLI / Gateway
          ↓
     Sapling Core
  (Roots + Rings + Policy)
          ↓
   Default Runtime (Pi)
          ↓
  Escalation Runtime (OMO)
          ↓
 Tools / LSP / AST / MCP / Bash
          ↓
 Distillation & Growth Loop
          ↓
 Roots / Rings / Branches update
```

## 10. Runtime Strategy

### Default Mode
- Pi-inspired lightweight runtime
- 간단한 탐색, 편집, 설명, 문서화
- 빠른 응답과 낮은 운영 비용 우선

### Grove Mode
- OMO-inspired orchestration
- plan-first / deep reasoning / background agents
- 병렬 탐색 및 강한 verifier 루프

### Sapling Core Role
- 어느 모드를 쓸지 결정
- 실행 결과를 성장 자산으로 변환
- 기억과 세션 계승 관리

## 11. Learning Loop

모든 작업 종료 시 아래 순서를 수행한다.

1. 실행 결과 수집
2. 성공/실패 요인 추출
3. 사용자/워크스페이스 영향 여부 판정
4. 규칙 후보 또는 스킬 후보 생성
5. confidence 부여
6. 다음 실행부터 router에서 활용

## 12. Deliverables

MVP 기준 필수 산출물:
- Python core package
- TS runtime bridge
- SQLite schema + migrations
- config files
- default policies
- evaluation suite
- AI-agent friendly bootstrap docs
- CLI entrypoint
- AGENTS.md + docs set

## 13. Implementation Order

1. Schema / repositories
2. Session + memory
3. Context compiler
4. Policy router
5. Pi bridge
6. Verifier
7. Distillation loop
8. OMO escalation
9. Evals and pruning
10. Gateways / advanced integrations
