# 06. Repository and File Architecture

이 문서는 **target repository layout** 을 설명한다.

- 아래 트리는 설계상 목표 구조이며, 현재 checkout 의 shipped file tree 를 그대로 복사한 것이 아니다.
- 현재 repo reality 는 루트 `AGENTS.md` 가 설명하는 것처럼 `sapling/`, `tests/`, `configs/`, `migrations/`, `sapling-spec-bundle/` 중심의 bootstrap implementation 이다.
- 특히 `apps/`, `skills/`, `prompts/`, `sapling/runtimes/` 같은 경로는 planned surface 로 읽어야 한다.

```text
sapling/
├── apps/
├── sapling/
│   ├── core/
│   ├── runtimes/
│   ├── bridges/
│   ├── storage/
│   ├── evals/
│   └── utils/
├── configs/
├── skills/
├── prompts/
├── tests/
├── docs/
└── migrations/
```

## Suggested concrete files

- `sapling/core/policy/router.py`
- `sapling/core/policy/scoring.py`
- `sapling/core/memory/roots_store.py`
- `sapling/core/memory/rings_store.py`
- `sapling/core/context/canopy_compiler.py`
- `sapling/core/learning/distill.py`
- `sapling/core/learning/rule_miner.py`
- `sapling/bridges/pi_bridge/client.ts`
- `sapling/bridges/omo_bridge/client.ts`
