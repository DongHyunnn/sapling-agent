# Part 10 — Session B Operational Hardening

## Goal

Session A 가 만든 실제 execution loop 를 **운영 가능하고 검증 가능한 상태** 로 harden 한다.

이 session 은 새로운 product surface 를 늘리는 것이 아니라, 이미 존재하는 execution path 를 안전하게 만들기 위한 ops/verification package 다.

## Deliverables

- primary authority references
  - `sapling-spec-bundle/docs/09_eval_and_ops.md`
  - `sapling-spec-bundle/docs/12_v1_contracts.md`
  - `sapling-spec-bundle/docs/13_v1_implementation_plan.md`
  - `sapling-spec-bundle/parts/part_08_eval_security_ops.md`
- SQLite hardening work on shipped surfaces
  - expected core file: `sapling/storage/db.py`
  - expected related tests: `tests/storage/`
- structured doctor / health expansion on shipped surfaces
  - expected files: `sapling/core/observability/health_report.py`, `sapling/api/handlers.py`, `sapling/cli.py`
- replay / recovery / verification coverage for the real execution loop
  - expected files: `sapling/evals/*`, `tests/evals/*`, `tests/core/*`, `tests/api/*`
- minimal repo automation baseline
  - expected surface: repo-managed `pytest` execution path
- explicit ops handoff note
  - what is now safe to replay
  - what concurrency/recovery gaps still remain

Parallel-safe early work:
- WAL / busy-timeout / retry strategy
- CI baseline
- doctor field expansion

Must wait for Session A stabilization:
- workflow-level replay fixture finalization
- crash/restart assertions against final execution result shape
- full end-to-end integration verification

Out of scope for Session B:
- inventing a new execution path
- changing growth semantics
- rewriting spec/roadmap text as a substitute for tests

## Acceptance criteria

- SQLite access path에 WAL 또는 동등한 concurrency hardening, busy handling, retry 전략이 추가된다.
- `doctor` / health surface 가 execution loop 와 관련된 운영 상태를 구조화된 결과로 보여준다.
- Session A 의 thin execution path 에 대해 replay, recovery, 또는 workflow verification coverage 가 추가된다.
- repo-managed test execution baseline 이 생긴다.
- ops hardening 결과가 sidecar-owned artifacts 기준으로 추적 가능하다.
- Session A 의 behavior contract 를 깨지 않고 안전성만 강화한다.
