# Part 02 — Pi Runtime Bridge (Default Path)

## Goal
기본 작업을 수행하는 경량 runtime 경로를 구현한다.

## Deliverables
- `sapling/bridges/pi_bridge/client.ts`
- Python-facing adapter interface
- result normalization
- bridge health check

## Acceptance criteria
- 단순 파일 수정 요청을 Pi bridge로 실행 가능
- 실패 시 표준 에러 구조 반환
- 실행 결과를 rings에 저장 가능
