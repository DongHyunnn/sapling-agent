# 11. AI Agent Bootstrap Guide

## 읽기 순서

1. `MASTER_SPEC.md`
2. `AGENTS.md`
3. `docs/03_architecture.md`
4. `docs/05_data_architecture.md`
5. 담당 파트 문서 (`parts/*.md`)

## Agent mission

당신의 목표는 Sapling의 MVP를 구축하는 것이다.

핵심 원칙:
- 성장 가능한 구조 우선
- 기본 경량 runtime 우선
- persistence와 policy를 first-class로 구현
- 모든 핵심 경계는 테스트 가능해야 함

## First PR target
- package scaffold
- config loader
- migrations
- session tables
- memory tables
- repositories
- basic CLI (`start`, `resume`, `doctor`)
- unit tests for repositories
