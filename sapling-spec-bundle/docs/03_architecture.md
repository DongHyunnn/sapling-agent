# 03. System Architecture

## Architecture Layers

```text
Interfaces
  ├─ CLI
  ├─ API
  └─ Gateway
        ↓
Context + Policy Core
  ├─ Roots manager
  ├─ Rings manager
  ├─ Canopy compiler
  └─ Router
        ↓
Runtime Layer
  ├─ Default Runtime (Pi bridge)
  └─ Grove Runtime (OMO bridge)
        ↓
Execution Tools
  ├─ file tools
  ├─ bash
  ├─ LSP
  ├─ AST
  ├─ MCP
  └─ verifiers
        ↓
Learning Layer
  ├─ distillation
  ├─ rule mining
  ├─ skill mining
  └─ pruning
        ↓
Storage Layer
  ├─ SQLite
  ├─ artifacts filesystem
  ├─ FTS
  └─ vectors
```

## Key Architectural Decisions

1. Core와 runtime을 분리한다.
2. 모든 장기 상태는 schema-backed store에 보존한다.
3. AGENTS.md 기반 규칙 수집을 first-class로 지원한다.
4. 기본은 light path, 필요 시만 grove path로 승격한다.
5. 성장 결과는 free-form 텍스트가 아니라 typed structures로 저장한다.
