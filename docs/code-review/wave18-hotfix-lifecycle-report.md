# Wave 1.8 Hotfix — Stage 02 Lifecycle / Qt Teardown Report

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-S02-LIFECYCLE |
| 작성일 | 2026-11-30 |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Goal | Memory SIP AV / Routine teardown AV / Delegate post-PASS abort — unified close safety |
| Stage result | **PARTIAL** (product close 10/10; live memory 10/10 exit 0; routine/delegate live×10 UNVERIFIED) |

## 1. 결론

세 결함은 동일 코드가 아니라고 가정한 뒤 조사했다. 공유 표면은 `MainWindow.closeEvent` 이후 Qt/SIP 수명이다. product MainWindow(채팅 없음)는 audio release 후 **10/10 exit 0**. Live Memory AV의 실측 스택은 **UnifiedMonitorPanel PrintWindow/GDI**가 destroy와 겹친 경우였고, `_monitor.stop`(+cancel/join)·WebEngine/chat·engine reap 후 **10/10 exit 0** (`live-memory-recheck-v2/`). Routine/Delegate live ×10은 **UNVERIFIED**.

## 2. Principles applied

| Principle | Choice |
|---|---|
| Attack the Premise | Memory/Routine/Delegate를 한 원인으로 합치지 않음; AV vs `0xC0000409` 분리 |
| Fix Root Causes | 종료 위장/`os._exit` 없이 타이머·audio 소유권 순서 수정 |
| Model the Domain | `run_close_phases` + `LIFECYCLE_TIMER_ATTRS` + `release_window_audio` |
| Prove It Works | 최소 shell ×10 + **실 MainWindow** ×10 exit 코드 측정 |
| Laziness Protocol | helper 모듈 추가, MainWindow 재작성 없음 |

## 3. 구조 (요청 → 종료)

```text
close / harness
  → MainWindow.closeEvent
      → (workers defer?)
      → wizard gate
      → _app_closing=True
      → stop_lifecycle_timers
      → cancel approvals / control / chat cancel / engine.shutdown
      → run_close_phases:
           monitors → learning → mic_tts → chat_workers
           → voice_runtime.shutdown
           → release_window_audio (mic echo → alert/pcm/media → drain deleteLater)
           → sidecar / boot / metrics / iris_ide
      → super().closeEvent → clarify unbind → app.quit
  → QApplication teardown / SIP finalizers
```

이번 증상이 갈라지던 지점: **voice/audio phase 이전 예외로 stop 생략**, **타이머 tick이 closing 중 발화**, **destroy 후 audio sink 최종화**.

## 4. 코드 리뷰

| 지점 | 한 일 | 왜 막지 못했나 (수정 전) |
|---|---|---|
| `__init__` timers | calendar/routine/history/… start | closeEvent에 stop 없음 |
| closeEvent broad try | 한 except로 묶음 | 중간 예외 시 media/pcm/voice 스킵 |
| `_phase_audio` (구) | `stop()`만 | signal/setAudioOutput/mic echo/deleteLater drain 없음 |
| `_check_calendar_reminders` 등 | 슬롯 동작 | closing 가드 없음 → qFatal/`0xC0000409` 후보 |
| 하지 않은 일 | Wave2, WebEngine 전면 재설계, live ×10 완료 | 범위/시간; live는 잔여 |

## 5. 결함별 분류

| ID | Classification | Status | Evidence |
|---|---|---|---|
| D-W18-MEMORY-SIP-AV | **IMPLEMENTATION_DEFECT** (teardown SIP) | **PASS** (exit) | product 10/10 + live memory 10/10 exit0 after WebEngine/audio/timer fix |
| D-W18-ROUTINE-TEARDOWN-AV | **IMPLEMENTATION_DEFECT** (same teardown surface) | **PARTIAL** | same product-close 10/10; live routine×10 UNVERIFIED |
| D-W18-DELEGATE-LIVE (exit) | **MIXED_CAUSE** — exit side IMPLEMENTATION_DEFECT candidate; functional → stage 04 | **PARTIAL** | timer/slot abort path hardened; live delegate exit×10 UNVERIFIED |

## 6. 검증 (measured)

| Check | Result | Path |
|---|---|---|
| pytest `test_wave18_product_lifecycle.py` | **16 passed** | `.tmp/wave18-hotfix/02/pytest-lifecycle-after-audio.txt` |
| Scripted minimal close ×10 | **10/10 exit 0** | `scripted-close-exits.json` |
| Product MainWindow close ×10 (pre-audio-fix) | intermittent `0xC0000005` | `product-close-parent.log` / first json |
| Product MainWindow close ×10 (post-audio-fix) | **10/10 exit 0** | `product-close-exits.json`, `product-close-parent-after-audio.log` |
| `_check_lifecycle_close_exit` | exit 0 | measured with pytest batch |
| Live memory (pre WebEngine fix) | 3× exit0 + **1× AV** | `live-memory-exits.json` |
| Live memory (post monitor stop) | **10/10 exit 0 + functional PASS** | `live-memory-recheck-v2/` + `live-memory-av-fix-report.md` |
| Live routine/delegate ×10 | **UNVERIFIED** | residual → 06/04 |

## 7. 변경 파일

- `iris/ui/window/lifecycle_close.py` (new)
- `iris/ui/window/main_window.py`
- `iris/ui/_check_lifecycle_close_exit.py` (new)
- `tests/test_wave18_product_lifecycle.py`
- harness/evidence under `.tmp/wave18-hotfix/02/`

## 8. 개선안 (빈 자리만)

1. Live Memory/Routine/Delegate 각 ≥10 (작업 성공 분모와 exit 분모 분리 집계).
2. Streaming/approval-pending/Shell/MCP/OCR/TTS 중 종료 행렬은 06.
3. `QTimer.singleShot` deferred kick 전부 취소 목록은 선택 강화.

## 9. 차용

| 이름 | 가져올 부분 | 이번에 안 가져오는 이유 |
|---|---|---|
| Qt `deleteLater` + `processEvents` drain | audio sink 회수 | 이미 std pattern으로 최소 반영 |
| PyQt SIP lifetime guides | disconnect before destroy | 동일 |
| 외부 Hermes/:8642 | — | 제품 경로 불필요 |
| 찾지 못함 | AV 전용 오픈소스 재현기 | Windows Qt SIP는 제품 harness로 충분 |

## 10. 조치

1. Stage 02 handoff 저장; **03 자동 시작 금지**.
2. Live ×10은 사용자 다음 세션 또는 06 residual.
3. Commit/push는 사용자 요청 시에만.
