# Wave 1.8 Hotfix 3 Final Patch Phase 01

> 2026-12-02 KST · 상태: 32,768 기본 실행 확인, 정식 벤치마크 준비 미완료

상세 기록: `docs/code-review/wave18-hotfix3/final-patch-phase01-runtime-token.md`. 관측 프로필: `docs/code-review/wave18-hotfix3/benchmark-profile-observed.json`. 환경 복원값: `docs/code-review/wave18-hotfix3/final-patch-phase01-ollama-before.json`.

- Ollama 0.40.15 / GPT-OSS 20B MXFP4, digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`. Parallel은 5에서 1로 바뀌었고 실제 서버 로그의 1개 슬롯으로 확인했다.
- 65,536 F16은 CUDA warmup에서 두 번 실패했다. 32,768 F16은 `/api/ps`, `ollama ps`, High 최소 추론과 IRIS Sidecar `READY` 턴으로 기본 실행을 확인했다. GPU 25/25 레이어, 실행 직후 14,255 MiB 사용 / 1,741 MiB 여유였다.
- 일반 대화의 8,192 생성 상한은 유지했다. 벤치마크 프로필은 16,384 생성, 1,024 안전 여유, 도구 스키마 전 입력 15,360을 사용한다. 실제 Provider `max_tokens`와 입력 초과 검사는 같은 예약량을 사용한다. 도구 노출 제한과 채팅·작업 기능은 유지했다.
- 긴 입력·긴 출력·장시간 안정성, seed 및 샘플러 일치, 공식 점수는 검증하지 않았다. Phase 02는 실제 문제의 입력 요구량과 생성 종료 이유를 확인해야 한다.
