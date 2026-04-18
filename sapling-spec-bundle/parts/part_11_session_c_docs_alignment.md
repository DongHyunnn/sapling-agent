# Part 11 — Session C Docs Alignment

## Goal

shipped implementation 과 spec-first planned surface 를 문서에서 명확히 분리한다.

이 session 은 코드 구현 세션이 아니라 **documentation alignment package** 다. 문서가 현재 repo reality 를 왜곡하지 않게 만드는 것이 목적이다.

## Deliverables

- primary authority references
  - `sapling-spec-bundle/docs/12_v1_contracts.md`
  - `sapling-spec-bundle/docs/13_v1_implementation_plan.md`
- supporting background reference
  - `sapling-spec-bundle/docs/14_external_adversarial_review_synthesis.md`
- must-review docs
  - `README.md`
  - `MASTER_SPEC.md`
  - `sapling-spec-bundle/README.md`
  - `sapling-spec-bundle/MASTER_SPEC.md`
  - `sapling-spec-bundle/docs/06_repo_architecture.md`
  - `sapling-spec-bundle/docs/07_api_and_config.md`
  - `sapling-spec-bundle/docs/11_ai_agent_bootstrap.md`
  - `sapling-spec-bundle/docs/13_v1_implementation_plan.md`
- explicit shipped-vs-planned wording cleanup
- bootstrap/read-order cleanup where current repo reality has changed
- cross-link cleanup so agents land on the right authoritative files
- handoff note documenting which docs remain intentionally planned

Out of scope for Session C:
- replacing `docs/13_v1_implementation_plan.md` with a new roadmap
- changing product direction by doc wording alone
- changing code just to match stale prose
- creating or revising acceptance criteria outside the authoritative contract/part docs

## Acceptance criteria

- 핵심 문서가 planned surface 를 shipped fact 처럼 말하지 않는다.
- bootstrap/read-order 문서가 현재 repo reality 와 충돌하지 않는다.
- README / MASTER_SPEC mirror pair 와 bundle mirror pair 의 핵심 메시지가 어긋나지 않는다.
- Session A/B/D 의 결과를 설명할 때도 source of truth 는 계속 `docs/12` 와 `docs/13` 로 유지된다.
- 이 session 은 acceptance criteria 나 ownership 을 새로 발명하지 않고, 기존 authoritative 문서를 더 정확히 연결한다.
- 이 session 은 numbered `parts/` 의 normative weight 를 이용해 roadmap scope 를 재정의하지 않는다.
