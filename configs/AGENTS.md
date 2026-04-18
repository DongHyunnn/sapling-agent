# AGENTS.md

## Scope

이 파일은 `configs/` 아래 YAML 설정 파일에만 적용된다.

## Role of `configs/`

- 이 디렉터리는 repo-root 기본 정책과 bridge metadata 를 담는 실제 runtime 입력이다.
- `sapling/config/loader.py` 는 각 YAML 을 stem 이름으로 로드한다.

## Current Files

- `bridges.yaml` — bridge capability / transport / contribution metadata
- `routing.yaml` — default mode, static rule ids
- `memory.yaml` — state dir, decay/stale thresholds
- `models.yaml` — default runtime/model labels
- `verifiers.yaml` — verifier defaults

## Local Rules

- 파일 하나가 concern 하나를 소유하게 유지한다.
- static defaults 와 learned runtime state 를 섞지 않는다.
- 새 설정은 loader 의 현재 stem-key 구조와 충돌하지 않게 추가한다.
- bridge config 는 host metadata 만 담고, durable ownership 을 주장하지 않는다.

## Anti-Patterns Here

- 여러 YAML 에 같은 ownership 을 중복 선언하기
- code-only constant 로 config ownership 을 우회하기
- bridge contribution 이 memory/routing/growth/writeback ownership 을 주장하게 두기
- config key shape 를 바꾸면서 loader/test 를 같이 고치지 않기
