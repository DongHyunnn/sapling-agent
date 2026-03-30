# 04. Runtime Routing and Handoff Spec

## Routing Modes

### Seed Mode
- very small tasks
- 빠른 질의응답
- 파일 1~2개 수준 수정
- verifier 최소

### Sapling Mode
- 기본 작업 모드
- Pi runtime 사용
- 소규모 코드 작업/문서화/설정 변경

### Grove Mode
- OMO escalation
- 멀티에이전트 동원
- deep planning / architecture / hard debugging / large refactor

## Example policy

```yaml
routing:
  seed_mode:
    when:
      complexity_score < 0.25
      file_count_estimate <= 2
      architecture_change == false
    runtime: pi

  sapling_mode:
    when:
      complexity_score < 0.55
      risk_score < 0.6
    runtime: pi

  grove_mode:
    when:
      complexity_score >= 0.55
      or architecture_change == true
      or parallel_research_needed == true
      or user_explicitly_requests_deep_work == true
    runtime: omo
```

## Handoff payload
- session summary
- active task spec
- relevant files
- workspace rules
- known pitfalls
- desired outcome
- verification requirements
