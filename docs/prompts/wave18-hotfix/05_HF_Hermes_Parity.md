# 05 — HF Hermes Capability Parity & Legacy Closure

**Mode:** Agent. 원본 HF-06. Master, 실행 계획, tracker, 01~04 handoff를 먼저 읽는다. 이 단계만 실행. 기존 202개 목록을 무의미하게 재작성하거나 모든 선택 기능을 선행 구현하지 않는다.

## 1. 기존 감사 기준
PIN `a382af23f4c067d23463b5781958684c2cda82bc`는 참고값; 실제 PIN/manifest/provenance 및 원본 Reference HEAD 확인. Reference dirty 수정과 PIN 소스를 구분. 기존 matrix: 202 rows (R16/T41/X31/D9/P105), disposition KEEP2 / INTEGRATE24 / REPLACE13 / EXTEND1 / ISOLATE3 / DEFER-W2 82 / DEFER-W3 3 / UNVERIFIED74. 검증 status UNVERIFIED198 / PARTIAL4 / PASS0. 두 집계를 혼동하지 않는다. 최신 CSV 재집계, 실제 코드와 증거 기준 사용.

## 2. 감사 및 증거 연결
- pinned core 41 도구, 기존 15개 잔여 도구, optional tools, dynamic registry, Plugin 105 manifests, CLI/gateway/hook/provider/feature flag/optional dependencies의 누락 여부 확인. manifest 존재는 활성/동등성 아님.
- Kanban 수량 15 vs 14 불일치, T18 `voice.tts_status` vs `voice.synthesize` 불일치 정정. 원본 실제 symbol/file/호출자와 제품 실행 권위 확인.
- 기존 202개 행의 검증 L1~L7 증거, 환경/모델, source fingerprint, 실제 수행 결과, 범위 및 담당 Wave 연결. 단일 경로 성공을 전체 기능 동등성으로 자동 승격하지 않는다. 이전 W18 증거는 현재 소스에 대한 영향 및 유효성을 확인한다.
- disposition UNVERIFIED 74개를 필수 기반/선택 기능/추가 조사로 명확히 분류하고 이유·활성 조건·호출자·위험·다음 Wave를 기록. 조사 불가 범위는 UNVERIFIED 유지. 기존 필수 기능을 이관 명목으로 누락하지 않는다.
- 분류율과 live parity율 별도 산출; 이미 구현된 기능의 재구현 금지. 필요한 작은 기능 연결/문서 불일치/정본 소유권만 수정. 이미지 생성, 범용 Computer Use, 신규 외부 OAuth/플랫폼, 고급 Kanban/Multi-Agent 등은 기존 범위대로 명시적으로 Wave 2 이관; 연구 인프라 Wave 3.

## 3. 필수 제품 경로
Memory/Wiki 분리, Skill, Todo, Clarify, Delegate, Routine, Session Search, Shell/IDE, MCP, Gateway, Vision, Qwen3-TTS Agent 통합의 실제 경로와 evidence 확인. 상태 조회와 실제 실행 구분. TTS `voice.synthesize`, `voice.play`, `voice.tts_status` 유지; 실제 WAV 합성, 재생 queue, 재생 완료 별도 검증. 기존 Qwen3 voice profile/tone/clone/자동·수동 재생 및 공통 Voice Runtime 유지. Hermes TTS provider 중복 설치 금지. 기존 live Vision 전용 모델 및 지원 capability 유지. Routine 예약/조회/수정/취소 및 재시작 중복 방지, session search scope, Memory 삭제/미회수와 Wiki hash, Skill lifecycle/권한, MCP 연결 관리 등 기존 제품 기능은 04/06과 증거 연계.

## 4. Runtime / Legacy
제품 기본 :8642 불필요, 외부 Hermes 설치 없는 Owned Core, 원본 registry/inline dispatcher 차단, SpeakTools/Policy/Approval 정본, Config writer, Memory 및 session 소유권, 호환·진단·복구·migration 경로 분리, Reference Home 보존, MIT/Provenance/Notices/IRIS license 보존 확인. 정적/동적 import, CLI shim, overlay, plugin loader, subprocess, setup payload의 실제 호출 관계 조사. 레거시 파일명 자체는 결함이 아니다. 실행 우회·중복 권위만 수정, 호출자·대체·패키징 증거 없이는 삭제 금지. migration flag 변경 금지.

## 5. 종료
갱신 `wave18-hermes-parity-matrix.csv`, 관련 inventory/scope 문서, `docs/code-review/wave18-hotfix-parity-report.md`, tracker/root cause matrix, `.tmp/wave18-hotfix/05/`, `wave18-hotfix-stage-05-handoff.md`. 분류율/검증율, 필수 항목 미검증, 선택 이관, 실제 소스 지문 및 실행 증거. 기존 필수 기능이 불명확하면 PARTIAL/UNVERIFIED. 06으로 자동 진행 금지.
