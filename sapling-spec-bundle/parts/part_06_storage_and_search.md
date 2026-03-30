# Part 06 — Storage, Search, and Artifacts

## Goal
관계형 저장, 아티팩트 저장, 검색 계층을 구현한다.

v1 scope note:
- 첫 shipping slice 에서는 schema/migrations, repositories, checkpoints, runtime_runs, tasks, resume read model 을 우선 구현한다.
- artifact manager, FTS, export/import 은 v1 core 뒤로 미뤄질 수 있다. 단 저장 계약을 깨지 않는 범위여야 한다.

## Deliverables
- repository interfaces
- migration scripts
- artifact manager
- FTS integration
- backup/export format

## Acceptance criteria
- referential integrity 보장
- keyword search 가능 또는 v1 core 에서는 deferred 로 명시 가능
- export/import 수행 가능 또는 v1 core 에서는 deferred 로 명시 가능
