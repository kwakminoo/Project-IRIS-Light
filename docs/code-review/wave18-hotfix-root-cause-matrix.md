# Wave 1.8 Hotfix — Root Cause Matrix

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-RCA-2026-11-30 |
| 작성일 | 2026-11-30 |
| 관련 | Master M4; stage 01 registration |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |

## 1. 결론

9개 고정 결함 ID와 추가 검증 공백을 등록한다. Stage 01에서 원인·수정이 확정된 것은 `D-W18-PYTEST-TTS-HF`뿐이며 분류는 **TEST_HARNESS_DEFECT**. Qt AV/abort류는 현재 세션에서 재실행하지 않았고 CLOSED 하지 않는다.

## 2. Matrix

| ID | Severity | Gate | Owner stage | Repro command / anchor | Call path | Classification | Repro now | Status |
|---|---|---|---|---|---|---|---|---|
| D-W18-PYTEST-TTS-HF | P1 | 12 | **01** | `pytest tests/test_tts_service_contract.py::CachedModelResolveTests -vv` | test → `patch("huggingface_hub…")` import → fail before product | **TEST_HARNESS_DEFECT** | Yes → fixed | **PASS** |
| D-W18-TODO-HOST-PROOF | P1 | 06 | **04** | todo_live ×3 | compact hid get_state when `todo` word matched | **IMPLEMENTATION_DEFECT** | Live 3/3 PASS after tool_surface fix | **PASS** |
| D-W18-CONTEXT-EFFECTIVE | P1 | 01/15 | **03** | `.tmp/wave18-hotfix/03/ollama-v1-context-probe.json` + layers | `/v1` ignore num_ctx → budget 4096 → GUI gauge | **IMPLEMENTATION_DEFECT** (advertised-as-usable) | Live ps 4096; gauge→safe budget | **PASS** |
| D-W18-MEMORY-SIP-AV | P1 | 03/11 | 02 | gui-chat `--product-memory` exit | timers/audio/WebEngine + **UnifiedMonitor PrintWindow stop** | **IMPLEMENTATION_DEFECT** | product 10/10 + live-memory-recheck-v2 10/10 | **PASS** (exit) |
| D-W18-ROUTINE-TEARDOWN-AV | P1 | 04/11 | 02 | routine_live then process exit | same teardown SIP surface | **IMPLEMENTATION_DEFECT** | product-close 10/10; live×10 UNVERIFIED | **PARTIAL** |
| D-W18-DELEGATE-LIVE | P1 | 06 | 02+04 | delegate_live ×5 | exit: timers/slots; functional→04 | **MIXED_CAUSE** | exit hardened; live exit×10 UNVERIFIED | **PARTIAL** |
| D-W18-SKILL-REUSE | P1 | 05/13 | **04** | skill_lifecycle | list description leak + bad resource + no completion gate | **IMPLEMENTATION_DEFECT** | Live lifecycle PASS | **PASS** |
| D-W18-GUI-TOOLS-MIXED | P1 | 11 | **04/06** | gui-chat mixed-only / product-tools | sidecar compact `if removed` dropped content-only apply → ContextOverflow | **IMPLEMENTATION_DEFECT** | GUI Mixed 2/2 PASS after identity gate | **PASS** |
| D-W18-CLEAN-OS | P1 | 14 | 06/07 | disposable Windows VM Setup | first-run Owned install | **ENVIRONMENT_DEFECT** | No VM; local Setup.exe absent | **BLOCKED** |

### Additional gaps (tracked, not renamed)

| Gap | Owner | Notes |
|---|---|---|
| FPR-13 incomplete / IDE product control | 06/07 | prior UNVERIFIED rows |
| GUI approve/deny, cancel/restart | 06/07 | matrix incomplete |
| Shell GUI repeat | 04/06/07 | |
| MCP transport / human deny | 04/06/07 | |
| Provider capability honesty | 03 | tied to context |
| Parity live ≠ classification | **05** | classification 100%; live PASS 0→5 (≈2.5%); Kanban/T18 doc gaps closed; GUI/Shell residual →06 |

## 3. D-W18-PYTEST-TTS-HF detail (closed in 01)

| Field | Value |
|---|---|
| Symptom | `ModuleNotFoundError: huggingface_hub` inside `unittest.mock.patch` |
| Expectation | Cached path with `local_files_only=True`; uncached/missing hub → repo id |
| Product behavior | `resolve_cached_tts_model` optional-imports hub; any Exception → repo id |
| Root cause | Test patched string target requiring installed hub; product venv correctly omits hub |
| Fix | Test injects fake `huggingface_hub` via `sys.modules`; adds missing-hub case |
| Product code | **unchanged** |
| Evidence | `.tmp/wave18-hotfix/01/pytest-tts-red.txt`, `pytest-tts-green.txt`, `full-pytest.txt` |

## 4. History

| Date | Change |
|---|---|
| 2026-11-30 | Initial registration from Master + prior wave2 handoff; TTS harness closed |
| 2026-11-30 | Stage 02: timer stop + close phases + ordered audio release; product MainWindow close 10/10 exit 0 after fix (pre-fix intermittent 0xC0000005). Live work×10 residual. |
| 2026-11-30 | Stage 03: CONTEXT-EFFECTIVE PASS — GUI used advertised; now `ContextWindowLayers.safe_usable_budget`; live `/v1`→ps 4096. |
| 2026-11-30 | Stage 04: TODO-HOST-PROOF + SKILL-REUSE PASS; GUI-TOOLS-MIXED PARTIAL (Headless OK). |
| 2026-11-30 | Stage 05: parity gap row closed for doc/symbol/evidence; live parity still incomplete (PARTIAL stage). |
| 2026-11-30 | Stage 06: GUI-TOOLS-MIXED PASS (compact identity); pytest abort MIXED_CAUSE fixed (test_mode quit + WebEngine keepalive); CLEAN-OS still BLOCKED; process_approval_gui AV residual. |
