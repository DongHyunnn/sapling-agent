# Part 04 — Policy Router and Growth Loop

## Goal
Sapling의 핵심 차별점인 성장 루프를 구현한다.

## Deliverables
- `sapling/core/policy/router.py`
- `sapling/core/policy/scoring.py`
- `sapling/core/policy/explain.py`
- `sapling/core/learning/distill.py`
- `sapling/core/learning/rule_miner.py`
- `sapling/core/learning/prune.py`

## Acceptance criteria
- deterministic한 기본 라우팅 가능
- outcome에서 rule 후보 생성 가능
- stale rule decay 적용 가능
- explain output을 사람이 읽을 수 있음
