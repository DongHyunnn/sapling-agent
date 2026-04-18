# AGENTS.md

## Scope

이 파일은 `migrations/` 아래 SQL schema migration 에만 적용된다.

## Role of `migrations/`

- migration 은 SQLite storage contract 의 단일 진실원이다.
- `sapling/storage/migrate.py` 가 파일명 정렬 순서대로 적용한다.

## Local Rules

- migration 은 누적적이고 idempotent 하게 유지한다.
- 이전 버전 DB 에서 최신 schema 로 올라가는 테스트를 함께 유지한다.
- 컬럼 추가/테이블 추가의 목적은 repository contract 와 연결되어야 한다.
- 파일명 순서는 semantic versioning 이 아니라 실행 순서다.

## Anti-Patterns Here

- 기존 migration 을 조용히 다시 써서 과거 상태를 깨기
- SQL 변경 후 migration count/idempotency test 를 갱신하지 않기
- code 가 기대하는 column 을 migration 없이 도입하기
- spec 에만 존재하는 테이블을 현재 구현 사실처럼 추가하기
