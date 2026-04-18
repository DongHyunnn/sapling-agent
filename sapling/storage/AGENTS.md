# AGENTS.md

## Scope

이 파일은 `sapling/storage/` 와 그 하위 repository 구현에만 적용된다.

## Role of `storage/`

- `storage/` 는 workspace-local SQLite 상태와 migration 흐름을 소유한다.
- 이 계층은 schema, bootstrap, repository boundary 를 관리하며 상위 계층의 정책을 대신 결정하지 않는다.

## Where To Look

| Need | Location | Notes |
|---|---|---|
| DB path / connection | `db.py` | `.sapling/state.db`, foreign keys |
| Migration runner | `migrate.py` | `migrations/*.sql` 적용 |
| Public bootstrap surface | `__init__.py` | `open_db`, `default_db_path`, `apply_migrations` |
| Repository entry hub | `repositories/__init__.py` | cross-module façade |
| Workspace identity | `repositories/workspaces.py` | alias, pin-primary, workspace id |
| Resume persistence | `repositories/resume.py` | snapshot/reducer surface |

## Local Rules

- schema 변경은 SQL migration, repository code, tests 를 함께 갱신한다.
- idempotent migration 을 깨지 않는다.
- JSON list/object 를 TEXT 에 저장하는 기존 관례를 함부로 바꾸지 않는다.
- workspace identity, resume head, checkpoint, fallback event 의 우선순위 규칙은 테스트로 고정한다.

## Anti-Patterns Here

- migration 없이 테이블/컬럼 shape 를 암묵 변경하기
- repository boundary 밖에서 같은 SQL 을 중복 작성하기
- durable state 를 free-form blob 하나로 뭉개기
- cross-workspace isolation 을 깨는 shortcut 추가하기
