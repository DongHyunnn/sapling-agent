# 02. Product Definition Document (PDD)

## Product Name
Sapling

## Product Type
Persistent growth-oriented agent system

## Product Objective
Sapling은 사용자별 작업 스타일과 프로젝트 문맥을 학습하여, 시간이 지날수록 더 좋은 실행 경로를 고르는 시스템을 제공한다.

## Functional Requirements

1. 세션 시작 시 이전 핵심 상태 복원
2. workspace-level 규칙 수집 및 병합
3. 요청 복잡도와 리스크 분석
4. 경량/승격 경로 선택
5. 작업 실행 및 산출물 기록
6. 결과를 memory/rule/skill로 distill
7. 다음 요청에 누적 활용

## Non-functional Requirements

- low-latency default path
- deterministic storage
- recoverable state
- auditable routing decisions
- testable policy engine
- local-first and portable

## KPIs

- default path latency
- unnecessary escalation rate
- successful resume rate
- rule reuse rate
- verifier catch rate
- policy precision over repeated tasks
