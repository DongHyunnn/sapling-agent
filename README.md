# Sapling

Sapling은 **사용자와 함께 성장하는 에이전트 시스템**이다. 처음에는 가벼운 도우미처럼 시작하지만, 세션과 작업을 거치며 사용자 선호, 프로젝트 규칙, 성공 패턴을 학습해 점차 더 숙련된 작업 파트너로 성장한다.

이 문서 묶음은 다음 전제를 기반으로 작성되었다.

- **지속성/기억/세션 계승**은 Hermes 계열 설계를 참고한다.
- **기본 코딩 런타임**은 Pi의 경량 구조를 참고한다.
- **복잡한 멀티에이전트 오케스트레이션**은 OMO의 에이전트 팀 구조를 참고해 내부용으로 편입한다.
- 최종 시스템의 핵심 차별점은 **성장(growth)** 이다. 단순히 여러 에이전트를 묶는 것이 아니라, 작업 결과를 정책과 스킬로 증류하여 다음 선택이 더 좋아지는 시스템을 만든다.

## 빠른 시작

AI agent에게 바로 먹일 때는 아래 순서로 입력한다.

상세 설계 문서와 작업 분해 문서는 주로 `sapling-spec-bundle/` 아래에 있다. 다만 repo-root `MASTER_SPEC.md` 와 `AGENTS.md` 는 계속 미러이자 진입점으로 유지된다.

정확한 canonical read order 는 `sapling-spec-bundle/docs/11_ai_agent_bootstrap.md` 와 `sapling-spec-bundle/docs/15_session_handoff_index.md` 를 따른다. 아래 목록은 빠른 진입용 포인터다.

1. `AGENTS.md`
2. `MASTER_SPEC.md`
3. `sapling-spec-bundle/docs/11_ai_agent_bootstrap.md`
4. 필요한 경우 `sapling-spec-bundle/parts/` 디렉터리 전체

## 핵심 용어

- **Roots**: 장기 기억과 사용자/프로젝트 기반 맥락
- **Rings**: 세션 히스토리와 성장 이력
- **Branches**: 재사용 가능한 스킬, 워크플로우, 서브에이전트 전략
- **Canopy**: 현재 세션에 주입되는 활성 컨텍스트
- **Prune**: 오래되거나 비효율적인 규칙/컨텍스트 정리
- **Graft**: 외부 런타임, 툴, MCP, OMO 팀 연결
- **Grove Mode**: 고난도 작업에서 여러 에이전트를 동원하는 승격 모드
