# 10. Risks and License Notes

## Primary technical risks

1. growth loop becomes noisy
2. routing overfits to narrow history
3. context bloat harms latency
4. OMO escalation becomes default too often
5. generated skills become stale or contradictory

## Mitigations
- confidence thresholds
- probation lifecycle for rules
- explicit prune jobs
- eval gates before activating skills
- bounded canopy budgets

## License / usage notes

- Hermes 계열: 구조와 아이디어를 참고하되, 실제 라이선스 조건을 확인하여 적절히 준수한다.
- Pi 계열: 확장/브리지 관점에서 연동한다.
- OMO 계열: 내부 사용 전제에서 구조와 에이전트 역할, 정책 개념을 참조할 수 있으나, 직접 재배포나 외부 배포를 전제로 한 재구현은 별도 법적 검토가 필요할 수 있다.
