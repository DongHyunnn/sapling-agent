# 05. Data Architecture

## Memory Model

### Roots
장기 기억
- user_profile
- workspace_profile
- preferences
- conventions
- stable skills/rules

### Rings
역사 기록
- sessions
- messages
- tool_calls
- artifacts
- outcomes
- lineage

### Canopy
현재 주입 상태
- concise summary
- relevant rules
- active files
- constraints
- open questions

### Branches
재사용 자산
- skill definitions
- workflow patterns
- verifier bundles
- know-how rules

## Core Tables

- users
- workspaces
- context_docs
- sessions
- messages
- session_summaries
- session_lineage
- tasks
- plans
- runtime_runs
- tool_calls
- artifacts
- verifications
- memory_items
- profile_traits
- workspace_conventions
- skills
- skill_versions
- knowhow_rules
- rule_evidence
- policy_decisions
- evaluations
- embeddings
