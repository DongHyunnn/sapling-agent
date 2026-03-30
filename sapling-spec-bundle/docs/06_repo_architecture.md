# 06. Repository and File Architecture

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
