# Part 09 — Session A Execution Loop

## Goal

Sapling에 **user-facing one-thin real execution loop** 를 추가한다.

이 session 의 목적은 다음 경로를 실제로 닫는 것이다.

`user input -> task submission -> route_task -> runtime execution -> durable outcome capture -> explain/resume visibility`

## Deliverables

- primary authority references
  - `sapling-spec-bundle/docs/12_v1_contracts.md`
  - `sapling-spec-bundle/docs/13_v1_implementation_plan.md`
  - `sapling-spec-bundle/parts/part_02_pi_runtime.md`
  - `sapling-spec-bundle/parts/part_07_interfaces_and_gateway.md`
- one user-facing task submission surface in shipped code
  - candidate surfaces: `sapling/cli.py`, `sapling/api/handlers.py`, `sapling/api/protocol.py`
  - if a new transport or request type is required, update the authoritative contract docs first instead of silently inventing a parallel contract here
- one orchestrated execution path in shipped code
  - expected core surfaces: `sapling/core/policy/router.py`, `sapling/core/runtime/pi_runtime.py`
- durable outcome recording that goes beyond creating a pending run
  - expected storage surfaces: `sapling/storage/repositories/runtime_runs.py`
- execution outcome visibility in shipped read surfaces
  - expected surfaces: `sapling/core/policy/explain.py`, `sapling/core/resume/surface.py`, `sapling/core/sessions/lifecycle.py`
- red-first tests for the actual thin execution workflow
  - likely locations: `tests/cli/`, `tests/api/`, `tests/core/`
- explicit handoff note for downstream sessions
  - run/result/event shape
  - what Session B may harden next
  - what Session D may consume as growth input

Out of scope for Session A:
- broad Grove execution
- generalized multi-runtime orchestration
- full growth logic
- broad ops hardening beyond what the thin execution loop strictly needs

## Acceptance criteria

- CLI or API 중 하나에서 실제 task input 을 제출할 수 있다.
- 제출된 task 는 `route_task()` 를 거쳐 runtime run 을 생성하고, 실제 execution path 로 이어진다.
- `pi_runtime.py` 는 더 이상 단순 성공 마킹 stub 으로만 끝나지 않고, 얇더라도 실제 작업 수행 의미를 가진다.
- execution 결과가 durable state 에 남고, `explain` 또는 `resume` surface 에서 관찰 가능하다.
- 이 얇은 workflow 를 검증하는 red-first test 가 추가되고 통과한다.
- Session D 가 활용할 수 있도록 outcome / event / result shape 가 문서화된다.
- 이 session 은 `docs/12`, `docs/13` 을 우회하는 별도 transport contract 를 만들지 않는다.
