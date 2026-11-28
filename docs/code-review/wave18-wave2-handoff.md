# Wave 1.8 → Wave 2 Handoff (Independent Verification)

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-W2-HANDOFF-2026-11-29 |
| 작성일 | 2026-11-29 |
| 판정 | **WAVE 2 DEVELOPMENT ENTRY: NO-GO** · **PRODUCTION: NO-GO** |
| Source | HEAD `98a0298…` dirty WT SHA `ac4232bf…` |

## 1. 구현 세션에 반환하는 수정 큐

| 결함 ID | 심각도 | Gate | 재현 | 기대 | 실제 | 관련 경로 | 가설 | 재검증 |
|---|---|---|---|---|---|---|---|---|
| D-W18-PYTEST-TTS-HF | P1 | 12 | `.venv\Scripts\python.exe -m pytest tests/test_tts_service_contract.py::CachedModelResolveTests -vv` | 2 PASS | `ModuleNotFoundError: huggingface_hub` on `patch("huggingface_hub.snapshot_download")` | `tests/test_tts_service_contract.py`, `services/voice_runtime/tts_service.py:resolve_cached_tts_model` | 테스트가 optional import를 모듈 패치로 강제; venv에 hf 없음. 제품은 except로 repo id 반환 | full pytest green |
| D-W18-TODO-HOST-PROOF | P1 | 06 | `.tmp/wave18/todo_live.py` → unique out under v18-05 | ≥5/5 host proof | 3/5; fail `expected one host proof, got 0` | `iris/runtime/todo_host.py`, todo live harness | 모델이 host attestation 없이 완료 주장 / get_state 환각 | Todo live 5/5 + failure matrix |
| D-W18-CONTEXT-EFFECTIVE | P1 | 01/15 | `.tmp/wave18/ollama-v1-context-probe.py` + budget | 실효 창이 요청과 정합하거나 UI가 4096을 정직 표시 | `/api/ps` 항상 4096; config 64000 | `iris/infrastructure/ollama_client.py`, sidecar instrument | /v1 ignores num_ctx; Modelfile no num_ctx | context gate criteria explicit |
| D-W18-MEMORY-SIP-AV | P1 | 03/11 | gui-chat `--product-memory` | exit 0 always | handoff sip AV once; independent v18-04 run PASS exit0 (not cleared) | MainWindow teardown | intermittent Qt lifetime | N clean Memory GUI exits across interpreters |
| D-W18-ROUTINE-TEARDOWN-AV | P1 | 04/11 | routine_live | functional PASS + exit 0 | functional PASS then exit `-1073741819` (`0xC0000005`) | routine live / Qt close | post-proof access violation | routine live exit 0 |
| D-W18-DELEGATE-LIVE | P1 | 06 | `.tmp/wave18/delegate_live.py` ×5 under v18-05 | 5/5 PASS + clean exit | functional 5/5 PASS; attempts 01·05 `SystemExit(3221226505)`/`0xC0000409` after PASS; 02–04 exit 0 | `delegate_host.py`, delegate live harness | marker OK; Qt-class abort after some runs | Delegate 5/5 with exit 0 |
| D-W18-SKILL-REUSE | P1 | 05/13 | skill_lifecycle_live | reuse host ToolResult | create…enable host_ok; reuse marker without ToolResult | skill manage / Speak | answered without skill.view host call | skill lifecycle full PASS |
| D-W18-GUI-TOOLS-MIXED | P1 | 11 | `.venv\Scripts\python.exe -m scripts.validate_wave17 gui-chat --product-tools --out .tmp\wave18-verification\v18-02\gui-tools-01` | 4-route all grounded | Mixed: `AssertionError: GUI state did not arrive before timeout` after Native/MCP PASS; `gui-chat.json` status PARTIAL | `scripts/validate_wave17.py` check_tools mixed send | product GUI mixed grounding/latency regression | GUI tools ×10 after fix |
| D-W18-CLEAN-OS | P1/BLOCKED | 14 | disposable Windows VM Setup | first-run Owned install | no VM | `dist/IRIS-Setup.exe` | 환경 부재 | clean OS L6 |

## 2. 이미 PASS로 남은 자산 (재구현 금지)

- Headless Native/MCP/Mixed 10/10 (gpt-oss:20b, tool_choice auto)
- Host evidence / completion land unit tests 20 PASS
- Runtime independence contracts (no :8642 product spawn)
- Gateway SSE/MCP live harness PASS (fixture approval)
- Isolated owned lifecycle install/update/rollback/recovery PASS
- Hermes PIN inventory 202-row classification (≠ live parity)

## 3. Wave 2 시작 조건

다음이 모두 green일 때만 개발 진입을 재검토한다.

1. Gate 12 full pytest 0 FAIL
2. Gate 06 Todo/Clarify/Delegate 실모델 기준 충족
3. Gate 11 GUI 도구 반복 + Memory 종료 안정
4. Context Gate 기준을 “managed vs solved”로 명시하고 충족
5. 필수 BLOCKED 항목 해소 또는 계약상 배포-only로 재분류(기준 약화 금지)

## 4. 금지

- 본 handoff를 Wave 2 GO로 인용
- 구현 중 검증 기준 약화
- U07–U11 신규 기능 착수 (NO-GO 동안)
