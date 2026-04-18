# AGENTS.md

## Scope

이 파일은 `tests/` 아래 전체 테스트 트리에만 적용된다.

## Test Style Here

- 테스트는 subsystem 기준으로 나뉜다: `api`, `bridges`, `cli`, `config`, `core`, `evals`, `storage`.
- 기본 스타일은 `unittest.TestCase` 다.
- fixture 는 `tempfile.TemporaryDirectory()`, `Path`, 실제 SQLite, loopback HTTP 같은 **작고 실제적인 로컬 상태** 를 사용한다.
- shared `conftest.py` 나 무거운 fixture layer 는 현재 없다.

## Where To Look

| Need | Location | Notes |
|---|---|---|
| CLI smoke style | `cli/test_cli_smoke.py` | stdout JSON 캡처 패턴 |
| API contract style | `api/test_sidecar_contracts.py` | typed error / envelope 검증 |
| HTTP roundtrip | `api/test_sidecar_http.py` | in-process server thread |
| Storage roundtrip | `storage/test_repositories.py` | real DB integration |
| Migration behavior | `storage/test_migrations.py` | idempotency + upgrade |
| Resume precedence | `storage/test_resume_reducer.py` | signal ordering |
| Runtime / router | `core/test_pi_runtime.py`, `core/test_router.py` | route + run behavior |
| Replay contracts | `evals/test_replay.py`, `evals/test_contracts.py` | typed fixture shape |

## Local Rules

- 새로운 테스트는 가능한 한 기존 subsystem 아래에 추가한다.
- mock-heavy unit test 보다 tempdir 기반의 실제 state roundtrip 을 선호한다.
- error path 는 message 가 아니라 typed code / stable shape 를 우선 검증한다.
- replay/eval fixture 는 frozen ids/timestamps 같은 결정성을 유지한다.

## Anti-Patterns Here

- 테스트마다 새로운 bespoke fixture framework 도입하기
- 전역 상태를 공유해 순서 의존성을 만들기
- prose assertion 으로 contract shape 검증을 흐리기
- 존재하는 subsystem 경계를 무시하고 임의의 테스트 폴더를 늘리기
