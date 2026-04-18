# 11. AI Agent Bootstrap Guide

## 읽기 순서

이 문서는 `sapling-spec-bundle/` 내부 기준으로 경로를 적는다.

1. 루트 `AGENTS.md`
2. `sapling-spec-bundle/AGENTS.md`
3. 가장 가까운 로컬 `AGENTS.md` (`docs/AGENTS.md` 또는 `parts/AGENTS.md`)
4. 루트 `MASTER_SPEC.md`
5. `docs/12_v1_contracts.md`
6. `docs/13_v1_implementation_plan.md`
7. `docs/15_session_handoff_index.md`
8. 담당 파트 문서 (`parts/*.md`)

## Agent mission

당신의 목표는 Sapling의 spec-first + bootstrap implementation 을 현재 repo reality 와 함께 이해하고, 맡은 범위의 실제 slice 를 안전하게 전진시키는 것이다.

핵심 원칙:
- 성장 가능한 구조 우선
- 기본 경량 runtime 우선
- persistence와 policy를 first-class로 구현
- 모든 핵심 경계는 테스트 가능해야 함

## First repository reality checks
- live Python package surface: `sapling/`
- runtime/config inputs: `configs/`
- durable schema changes: `migrations/`
- actual test surface: `tests/`
- authoritative implementation contracts: `docs/12_v1_contracts.md`
- implementation sequencing: `docs/13_v1_implementation_plan.md`

이 저장소는 빈 scaffold 가 아니라 이미 bootstrap implementation 을 포함한다. 따라서 새 작업을 시작할 때는 package scaffold 를 다시 상정하기보다, 현재 구현과 계획 문서를 함께 읽고 shipped surface 와 planned surface 를 구분해야 한다.
