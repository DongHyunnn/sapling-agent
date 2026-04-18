# AGENTS.md

## Scope

이 파일은 `sapling/` 아래 Python 구현에만 적용된다.

## Role of `sapling/`

- `sapling/` 은 현재 동작하는 Python 패키지다.
- 이 트리는 설계 문서가 아니라 **실제 구현 surface** 다.

## Package Map

```text
sapling/
├── cli.py
├── api/
├── bridges/
├── config/
├── core/
├── evals/
└── storage/
```

## Subtree Roles

- `api/` — sidecar protocol, request dispatch, HTTP server
- `bridges/` — host bridge metadata와 sidecar client helper
- `config/` — repo-root config loader
- `core/` — routing, session, resume, learning, observability
- `evals/` — contract/replay helper
- `storage/` — DB bootstrap, migration, repository layer

## Local Rules

- package 내부 기본값은 하드코딩보다 config loader 를 통하게 한다.
- storage 접근은 repository/helper 를 우선하고, ad-hoc SQL 은 schema/test 와 함께만 도입한다.
- contract surface 변경은 API/CLI 결과 shape 와 테스트를 같이 갱신한다.
- `TypedDict` 와 typed payload 관례를 유지한다.

## Anti-Patterns Here

- config ownership 을 우회해 상수를 여러 모듈에 중복 선언하기
- handler/CLI 에서 persistence 세부사항을 흩뿌리기
- bridge code 가 durable ownership(memory/routing/growth/writeback)을 주장하게 만들기
