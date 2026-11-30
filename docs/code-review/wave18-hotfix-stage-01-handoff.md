# Wave 1.8 Hotfix — Stage 01 Handoff

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-S01-HANDOFF |
| 작성일 | 2026-11-30 |
| Goal | Baseline + env + pytest TTS harness only |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Stage result | **PASS** (with cloud live deferred; C catalog BLOCKED) |
| Next | Stage **02** only — do **not** auto-start |

## 1. 결론

Stage 01 완료. `D-W18-PYTEST-TTS-HF`는 테스트 경계 주입으로 해결했고 제품 TTS 소스는 그대로다. Full first-party pytest **1413 passed / 3 skipped**. 모델 접근: Control·L READY, C BLOCKED(카탈로그 없음), F 승인 대기. Qt/Lifecycle 재현은 02로 넘긴다.

## 2. What changed

| Path | Change |
|---|---|
| `tests/test_tts_service_contract.py` | Fake `huggingface_hub` via `sys.modules`; missing-hub case added |
| `services/voice_runtime/tts_service.py` | **unchanged** |
| Docs under `docs/code-review/wave18-hotfix-*.md` | baseline, RCA, tracker, model-comparison draft, this handoff |
| Evidence `.tmp/wave18-hotfix/{baseline,01}/` | env, preflight, pytest red/green/full, fingerprint |

## 3. Verification (measured)

| Check | Result |
|---|---|
| Red CachedModelResolveTests | 2 FAIL — `pytest-tts-red.txt` |
| Green CachedModelResolveTests | 3 PASS — `pytest-tts-green.txt` |
| Full `test_tts_service_contract.py` | 7 PASS / 1 SKIP |
| Full `pytest -q tests` | **1413 PASS / 3 SKIP**, exit 0 |
| NVIDIA GET `/models` | ok, 30 models; C missing; F present |
| Qwen3-TTS live | UNVERIFIED (Voice venv path absent) |

Source fingerprint: `.tmp/wave18-hotfix/01/source-fingerprint.json`  
Key SHA: `tests/test_tts_service_contract.py` = `4f694cbe1f6c6a98eb848a191e0c6fce699d9002b07f48af06dc83aa3ad108a6`

## 4. P0 / P1 / P2 for next stages

| Priority | Item | Owner |
|---|---|---|
| P0 | Memory SIP AV / Routine AV / Delegate exit abort — isolate & fix | 02 |
| P1 | Context effective honesty | 03 |
| P1 | Todo host proof, Skill reuse, GUI Mixed | 04 |
| P2 | Cloud C unavailable; F live approval | user + 04/06 |
| BLOCKED | Clean Windows VM | 06/07 |

## 5. Open / BLOCKED

- All Qt intermittent crashes remain **OPEN** (not CLOSED).
- C model unavailable **BLOCKED** (no auto-swap).
- F live **BLOCKED_PENDING_USER_APPROVAL**.
- CLEAN-OS **BLOCKED**.

## 6. Stage 02 entry package

Read first:

1. `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`
2. `docs/code-review/wave18-hotfix-execution-plan.md`
3. `docs/code-review/wave18-hotfix-verification-contract.md`
4. **This handoff** + `wave18-hotfix-tracker.md` + `wave18-hotfix-root-cause-matrix.md`
5. Prompt: `docs/prompts/wave18-hotfix/02_HF_Lifecycle_Repair.md`

Suggested isolated repros (child process; do not collapse causes):

```powershell
# Memory SIP / intermittent AV — prior path
.\.venv\Scripts\python.exe -m scripts.validate_wave17 gui-chat --product-memory --out .tmp\wave18-hotfix\02\memory-repro

# Routine teardown AV
# use prior routine_live harness under .tmp/wave18/ with new out dir under .tmp/wave18-hotfix/02/

# Delegate post-PASS 0xC0000409
# prior .tmp/wave18/delegate_live.py ×10 new-process exits; separate scripted vs live
```

Expect: ≥10 new-process exits each for Memory/Routine/Delegate; exit 0; no owned child leak. Follow `qt-slot-abort` project rules. No `os._exit(0)` fake.

## 7. Commands to re-check stage 01

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_tts_service_contract.py::CachedModelResolveTests -vv
.\.venv\Scripts\python.exe -m pytest -q tests
```

## 8. Forbidden

- Wave 2 / PRODUCTION GO
- Auto-start stage 02 in this session
- Commit/push unless user asks
- Installing `huggingface_hub` into product `.venv` “to make tests pass”

## 9. Implementation status word (stage only)

Stage 01 deliverables complete for Hotfix chain. Overall Hotfix remains **in progress**. Final GO only in stage 07.
