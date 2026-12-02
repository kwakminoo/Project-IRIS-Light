# Wave 1.9 Hotfix Phase 02 — Context Engineering

기록일: 2026-12-02. 최종 판정은 **CONDITIONAL_READY**이다. 구현과 CPU 회귀 검증은 완료했고, 실제 GPT-OSS의 일반 대화와 저장 결과 검색·부분 조회는 통과했다. 종합 다단계 GPU 작업 완료까지 검증된 상태는 아니다.

- 전용 Ollama 11437에서 원본 GPT-OSS 20B MXFP4, 실제 131,072 컨텍스트, Q8 K/V, Flash Attention, Parallel 1을 유지했다. 일부 MoE CPU 오프로딩이 있으며 기존 기본 모델/서버 설정은 바꾸지 않았다.
- 모델에 전달하는 도구는 요청에 맞춰 선택한다. 일반 질문의 직렬화 스키마는 1,174→372토큰, 실제 일반 대화 입력은 1,075→668토큰이었다. 단일 합성 사례의 측정이며 전체 업무 성능 향상을 뜻하지 않는다.
- 기존 SQLite/GZIP 저장소를 재사용해 긴 도구 결과에 Artifact ID와 미리보기를 제공한다. 새 `artifact_read`는 세션·워크스페이스·주체·원본 동작 권한을 검사하고 저장본을 검색/부분 조회한다. 원본 명령은 재실행하지 않는다.
- 사용자 제약이 담긴 오래된 대화를 무조건 삭제하지 않는다. 기존 Todo 의존성과 완료 증거를 유지한다. 안전하게 줄일 수 없으면 컨텍스트 초과를 차단한다.
- 기존 132개 도구 이름/인자 스키마 유지, 신규 조회 도구 1개. IRIS-Model 학습 파일/데이터/가중치는 수정하지 않았다.

관련 회귀 220 passed / 1 skipped, 마지막 빠른 Core 78 passed. 실제 저장 로그 검색·부분 읽기는 모델 3회/도구 2회, 16.82초에 성공했다. 수정된 종합 작업은 첫 응답의 8,192 생성 한도 도달 후 다음 호출에서 Commit 여유 8 GiB 미만 보호 중단이 발생했다. 파일 수정/테스트 완료로 판정하지 않는다.

저장소는 7일/256 MiB 한도와 기존 개인정보 필터를 사용한다. 원본 도구가 이미 잘랐거나 개인정보 정책상 제거한 내용은 복구하지 못한다. 새 GUI 시각 검증·장시간 스트레스·공식 전체 벤치마크는 수행하지 않았다.

[최종 인수인계](../../docs/code-review/wave19-hotfix/phase-02/final-handoff.md) · [검증 결과](../../docs/code-review/wave19-hotfix/phase-02/validation-results.md) · [Phase 03 잔여 검증](../../docs/code-review/wave19-hotfix/phase-02/phase03-entry-gate.md) · [학습 계약 변경](../../docs/code-review/wave19-hotfix/phase-02/training-contract-delta.md)
