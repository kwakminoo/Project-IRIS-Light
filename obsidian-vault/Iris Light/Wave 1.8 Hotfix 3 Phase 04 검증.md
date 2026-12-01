# Wave 1.8 Hotfix 3 Phase 04 검증

> 2026-12-01 KST · 상태: **BLOCKED** (Wave 1.9 정식 벤치마크 진입 불가)

상세 근거: `docs/code-review/wave18-hotfix3/phase-04-final-integration.md`. 관측 프로필: `docs/code-review/wave18-hotfix3/benchmark-profile-observed.json`.

- 실제 GPT-OSS 20B High: 모델 최대 131,072, Ollama 할당과 IRIS 유효 컨텍스트 4,096, 생성 한도 1,024. 두 파일의 실제 네이티브 읽기 결과로 합계 42를 반환했다.
- 같은 작업의 초기 두 Provider 호출이 각각 생성 한도 1,024토큰에 도달했다. 호출별 종료 이유를 보존하지 않아 반복 잘림 여부를 확정할 수 없으므로 T02는 부분 검증이다.
- 채팅별 문맥, 초기화, 원본 기록, 압축, 게이지, 과거 대화 검색은 관련 결정론적 검사를 통과했다. 압축은 추출식이며 LLM 요약 경로와 오래된 제약 보존 보장은 없다.
- Ollama 로그에서 MXFP4, KV `f16`, 동시 슬롯 5개, GPU 25/25 레이어를 확인했다. Seed 적용과 완전한 샘플링 일치는 미확인이다. Benchmark Profile 준비 검사가 이를 차단한다.
- 정식 벤치마크나 Wave 1.9 구현은 실행하지 않았다.
