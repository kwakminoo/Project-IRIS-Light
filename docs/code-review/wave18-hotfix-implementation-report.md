# Wave 1.8 Hotfix — Implementation Report (Stage 06)

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-IMPL-2026-11-30 |
| 작성일 | 2026-11-30 |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Stage | 06 Product Regression & Implementation Handoff |
| Status word | **HOTFIX PARTIAL** |
| Final GO | **Forbidden** (07 only) |

## 1. 결론

01~05에서 연 제품·하네스 결함을 회귀로 묶고, Stage 06에서 추가로 닫힌 것은 GUI Mixed compact 적용 게이트와 pytest 중반 `0xC0000409`(test_mode MainWindow / WebEngine 수명)이다. first-party `pytest -q tests`는 **1431 passed / 3 skipped**(Stage 01 대비 +신규 테스트 포함). Clean Windows VM·Installer L6·일부 GUI 승인 경로는 미완이다. 독립 재인증(07) 전까지 Wave 2 / PRODUCTION GO 금지.

## 2. Principles applied

| Principle | Choice |
|---|---|
| Sequence Work into Verifiable Units | 명령 조사 → abort 재현 → 최소 수정 → 전체 pytest → handoff |
| Fix Root Causes | GUI Mixed는 `if removed` 길이 게이트; abort는 shared `app.quit` / instance=None drain skip / mid-session WebEngine destroy |
| Laziness Protocol | timeout 증가·스킵 약화 없이 최소 경로만 수정 |
| Prove It Works | `.tmp/wave18-hotfix/06/` 실명령 증거 |

## 3. Production / harness changes (this stage)

| Path | Change |
|---|---|
| `iris/engine/_sidecar_main.py` | content-only compact 적용을 list identity 변경 기준으로 |
| `tests/test_wave17_adaptive_context.py` | compact-apply 회귀 |
| `iris/ui/window/main_window.py` | `test_mode`에서 `app.quit()` 생략; closeEvent `drain_delete_later(..., deferred=False)` |
| `iris/ui/window/lifecycle_close.py` | DeferredDelete 펌프 + `finish_test_mode_window` |
| `tests/test_attachment_pipeline.py` | instance=None 제거; finally surfaces keepalive (mid-suite destroy 금지) |
| `tests/test_wave18_product_lifecycle.py` | destroy helper 계약 |
| `tests/conftest.py` | `ensure_qt_webengine_ready()` 후 공유 `QApplication` |
| Docs / tracker / RCA / fingerprints | Stage 06 갱신 |

01~05에서 이미 착지한 변경(TTS harness, lifecycle_close, context layers, todo/skill surface 등)은 유지한다.

## 4. Defect board after Stage 06

| ID | State | Notes |
|---|---|---|
| D-W18-PYTEST-TTS-HF | PASS | 01 |
| D-W18-TODO-HOST-PROOF | PASS | 04 |
| D-W18-CONTEXT-EFFECTIVE | PASS | 03 |
| D-W18-MEMORY-SIP-AV | PASS (exit) | 02 |
| D-W18-SKILL-REUSE | PASS | 04 |
| D-W18-GUI-TOOLS-MIXED | **PASS** | 06 live GUI Mixed 2/2 + compact fix |
| D-W18-ROUTINE-TEARDOWN-AV | PARTIAL | product-close OK; live×10 UNVERIFIED |
| D-W18-DELEGATE-LIVE | PARTIAL | functional OK; live exit×10 UNVERIFIED |
| D-W18-CLEAN-OS | **BLOCKED** | no disposable VM; Setup.exe absent locally |

## 5. Three-Track summary

| Track | Result |
|---|---|
| A Product | pytest 1431/3; FPR contracts 17P/8U; live FPR 21P/4U; validate native/mcp/mixed/gateway PASS; GUI Mixed 2/2 PASS; process_approval_gui FAIL `0xC0000005` |
| B Model | L Ready; Control fixtures OK; C catalog BLOCKED; F approval pending — no auto swap |
| C Env | Owned lifecycle PASS; CLEAN-OS BLOCKED; installer_lifecycle / ide_product_control UNVERIFIED |

## 6. Evidence root

`.tmp/wave18-hotfix/06/` — full-pytest-green, fpr13-*, validate/*, gui-mixed/, pytest-abort/, source-fingerprint.json, l2-contracts*

## 7. Next

Stage **07** Independent Recertification only after user starts a new session. Do not auto-run.
