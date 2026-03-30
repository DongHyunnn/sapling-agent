# Part 05 — Context, AGENTS, and Branches

## Goal
프로젝트 규칙, AGENTS.md, README, 생성 스킬을 결합해 현재 세션용 Canopy를 구성한다.

v1 scope note:
- 첫 shipping slice 에서는 AGENTS/rules loading, workspace scanning, canopy compilation 을 우선 구현한다.
- skill registry 는 minimal read path 또는 deferred surface 여도 된다. 단 canopy compile 계약과 active-memory budget 은 v1 에 포함된다.

## Deliverables
- `sapling/core/context/agents_loader.py`
- `sapling/core/context/workspace_scanner.py`
- `sapling/core/context/canopy_compiler.py`
- `sapling/core/branches/skill_registry.py`

## Acceptance criteria
- 여러 레벨의 AGENTS/rules를 병합 가능
- 현재 작업 관련 branch만 선별 가능 또는 v1 minimal mode 에서 branch registry 를 안전하게 축소 가능
- canopy가 예산 내로 잘려서 생성됨
