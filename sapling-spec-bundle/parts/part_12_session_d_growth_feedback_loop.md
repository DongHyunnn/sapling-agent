# Part 12 — Session D Growth Feedback Loop

## Goal

Session A 의 실제 outcome 을 Sapling의 growth loop 로 연결한다.

이 session 의 목적은 현재의 narrow bootstrap learning 을 넘어, 실제 실행 결과가 candidate / convention / routing influence 로 이어지는 **one-thin real feedback path** 를 만드는 것이다.

## Deliverables

- primary authority references
  - `sapling-spec-bundle/docs/12_v1_contracts.md`
  - `sapling-spec-bundle/docs/13_v1_implementation_plan.md`
  - `sapling-spec-bundle/parts/part_04_policy_and_growth.md`
- shipped growth surfaces
  - `sapling/core/learning/distill.py`
  - `sapling/core/learning/rule_miner.py`
  - `sapling/core/learning/candidates.py`
  - `sapling/core/learning/prune.py`
- shipped persistence/read-model surfaces
  - `sapling/storage/repositories/candidate_skills.py`
  - `sapling/storage/repositories/workspace_conventions.py`
  - `sapling/storage/repositories/fallback_events.py`
  - any new learned-signal persistence surface if truly required
- router consumption boundary
  - expected consumer surface: `sapling/core/policy/router.py`
  - expected explain/read visibility surfaces: `sapling/core/policy/explain.py`, `sapling/core/memory/*`, `sapling/core/context/*`
  - learned signal must remain additive to config-owned routing behavior in the first shipping slice
- red-first tests for outcome -> growth artifact -> routing/explain visibility
  - likely locations: `tests/core/`, `tests/storage/`, `tests/api/`, `tests/evals/`
- explicit note of what evidence shape from Session A is assumed

Dependencies:
- Session A outcome/event/result surface must be stable enough to consume
- Session B verification posture is highly desirable before finalizing replay-based growth checks

Out of scope for Session D:
- inventing a broad autonomous planner
- changing Seed / Sapling / Grove mode semantics
- speculative learning paths with no real execution evidence

## Acceptance criteria

- 실제 execution outcome 에서 growth artifact 를 생성하는 경로가 생긴다.
- `rule_miner.py` 는 더 이상 pure stub 상태로만 남지 않는다.
- `distill.py` 는 fallback approval 하나만 보는 좁은 trigger 를 넘어서 실제 outcome signal 을 사용한다.
- candidate / convention lifecycle 이 real evidence 에 의해 업데이트된다.
- learned signal 이 routing 또는 explain surface 에서 관찰 가능하게 연결된다.
- growth behavior 가 replay 또는 deterministic test 로 검증 가능하다.
- learned signal 이 static/config-owned routing rules 를 대체하는 primary source 가 되지 않는다.
