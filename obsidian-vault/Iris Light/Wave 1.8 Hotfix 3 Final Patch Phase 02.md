# Wave 1.8 Hotfix 3 Final Patch Phase 02

> 2026-12-02 KST · 상태: 압축 안전성 및 호출별 기록 보완, 정식 벤치마크 차단 유지

상세 근거와 테스트: `docs/code-review/wave18-hotfix3/final-patch-phase02-context-benchmark.md`. 관측 계약: `docs/code-review/wave18-hotfix3/benchmark-profile-phase02-contract.json`.

- 오래된 대화의 목표·제약·결정·실행 결과를 잘라내지 않도록 은퇴 메시지의 원문과 ID를 보존한다. 예산에 맞지 않으면 압축을 거부한다. 원본 History와 승인·실행 상태는 별도 유지된다.
- 기존 컨텍스트 원형 게이지는 선택된 채팅의 추정 입력량, 실제 Ollama 할당, 생성 예약을 구분해 보여준다.
- Provider 응답별 실제 토큰, 원래 종료 이유, 호출 시간 및 오류를 실행 이벤트로 기록한다. `length`와 `unknown`을 구분하고 상세 추론 원문을 Wiki에 저장하지 않는다.
- B/C 공통 계약은 GPT-OSS 20B MXFP4, 32,768 컨텍스트, High, Parallel=1, F16 KV, 호출당 생성 16,384, 도구 0개다. temperature/top-p/seed 백엔드 적용은 확인되지 않아 정식 평가를 차단한다.
- 수정된 Core를 기존 활성 설치본에 반영했다. 설치본의 짧은 로컬 High 턴은 `READY`로 종료했고 호출별 `stop`, 입력 1,062, 생성 51을 확인했다. Phase 03은 긴 턴 통합 검증을 맡는다. 공식 도구 어댑터와 채점기는 Wave 1.9 범위다.
- 별도 주입 실행에서 응답 전 오류 시도 4건이 기록됐다. 실제 Provider 호출 여부는 확인되지 않았으며 안정성 문제 판단은 Phase 03에 남긴다. 모의 Provider의 `length`→`stop` 기록 경로는 통과했다.
