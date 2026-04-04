# Part 07 — Interfaces and Gateway

## Goal
CLI/API/게이트웨이 인터페이스를 정의하고 최소 구현한다.

## Deliverables
- `apps/sapling-cli/*`
- `apps/sapling-api/*`
- `sapling/bridges/gateway_bridge/*`
- bridge capability descriptors
- extension contribution declaration surface

## Acceptance criteria
- CLI로 session start/resume 가능
- doctor가 bridge/db/config 상태를 점검 가능
- explain 명령으로 routing rationale 조회 가능
- bridge capability를 sidecar가 읽을 수 있지만 memory/routing/growth ownership은 sidecar에 남아 있음
- command/hook/agent/skill/MCP contribution 선언은 가능하지만 새 routing mode를 만들 수 없음
- API surface가 `session.start`, `resume.get`, `doctor.get`, `session.focus`, `workspace.pin_primary`, `checkpoint.create`를 계약 형태로 노출함
- gateway bridge가 구조화된 capability mismatch를 보고 가능
