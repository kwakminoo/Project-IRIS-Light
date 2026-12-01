# Wave 1.8 Hotfix 3 Final Patch Phase 03

> 2026-12-02 KST · **BLOCKED**: 현재 32,768 컨텍스트 GPT-OSS 20B가 CUDA 빈 워밍업에서 실패한다.

상세 근거·설정·F01–F04·코드 식별자·Wave 1.9 인수인계: `docs/code-review/wave18-hotfix3/final-patch-phase03-entry-gate.md`. 실행 프로필은 `docs/code-review/wave18-hotfix3/benchmark-profile-phase02-contract.json`의 과거 관측값이다.

- Parallel=1, 32,768 설정, F16 KV, 25/25 GPU 레이어는 로그에서 확인했다. 이번 `/api/ps`는 빈 목록이다. 장문 High 요청 1회와 짧은 진단 2회는 모두 워밍업 CUDA 오류/HTTP 500으로 끝나 실제 할당·입력 토큰·생성량·종료 이유가 없다.
- 합성 관측을 정식 평가 준비 검사에서 분리했다. 정식 점수는 샘플링·seed·Runner 증거가 부족해 계속 차단된다. 압축의 중간 제약·원본·실행 참조, 게이지, 채팅/평가 격리는 집중 회귀로 확인했다. 실제 다단계 High 작업과 B/C 비교는 환경 오류로 수행하지 못했다.
- Phase 03 실제 요청: IRIS 0, 순정 Ollama 3, 성공 Provider 호출 0. 새 코드 이후 집중 회귀 19건 통과. 공식 평가·다른 모델·vLLM·병렬 검사는 수행하지 않았다.
- Wave 1.9 인수인계: 안정적인 32,768 로드와 장문·네이티브 작업·B/C 조건을 최소 실측으로 재확인하고, 공식 도구/데이터셋 어댑터와 예산 강제 Runner를 구현해야 한다. vLLM 및 Parallel>1은 Wave 3 범위다.
