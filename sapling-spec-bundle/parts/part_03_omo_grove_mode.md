# Part 03 — OMO Grove Mode (Escalation Path)

## Goal
고난도 작업을 위한 Grove Mode를 구현한다.

v1 scope note:
- 첫 shipping slice 에서는 Grove routing outcome 과 handoff contract 정합성을 먼저 고정한다.
- 실제 Grove execution path 는 v1 에 포함될 수도 있고 defer 될 수도 있다.
- defer 되는 경우에도 escalation payload, rationale logging, reconciliation contract 은 문서/저장 구조 수준에서 유지한다.

## Deliverables
- `sapling/bridges/omo_bridge/client.ts`
- `sapling/core/orchestration/grove_handoff.py`
- escalation logs
- reconciliation logic

## Acceptance criteria
- escalation payload validation 통과
- 결과를 표준 구조로 수집 가능 또는 v1 defer 시 recorded routing outcome 으로 명시적 처리 가능
- policy_decisions에 handoff rationale 기록
