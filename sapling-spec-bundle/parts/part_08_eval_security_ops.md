# Part 08 — Evaluation, Security, and Operations

## Goal
품질을 측정하고 안전하게 운영할 수 있는 최소 운영 체계를 구현한다.

## Deliverables
- `sapling/evals/*`
- `sapling/core/observability/*`
- security policy docs
- sample nightly maintenance flow
- replay fixture corpus
- handoff fidelity checks
- bridge and extension safety checks

## Acceptance criteria
- 최소 3종 eval suite 실행 가능
- 위험한 shell 실행에 대한 policy hook 존재
- prune / doctor / health report 생성 가능
- replay fixture로 resume/routing/fallback/handoff/bridge safety를 결정적으로 재실행 가능
- handoff artifact가 sidecar-owned data만으로 replay 가능
- candidate lifecycle replay가 fixture 기반으로 검증 가능
- extension declaration safety failure가 구조화된 결과로 드러남
- bridge credential/state, artifact path safety, audit log 요구가 doctor 또는 eval 결과에 반영됨
- golden contract tests가 replay/eval 체계의 일부로 존재함
- sample nightly maintenance flow가 운영 체크 또는 보고 흐름으로 검증 가능함
