# Wave 1.8 Hotfix — Stage 01 Baseline

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-BASELINE-2026-11-30 |
| 작성일 | 2026-11-30 |
| 단계 | 01 HF Baseline & Environment |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` (`main`) |
| 목적 | Hotfix 착수 기준선·환경·재현 상태 고정 |

## 1. 결론

현재 HEAD는 계획 문서의 참고 커밋과 같다. 이전 독립 인증(`98a0298` + dirty fingerprint)은 **현재 소스 인증이 아니다**. Stage 01에서 Gate 12의 pytest TTS 2 FAIL을 하네스 경계 주입으로 제거하고, full first-party pytest는 **1413 passed / 3 skipped**로 측정했다. Cloud C는 카탈로그 부재로 BLOCKED, F는 카탈로그 존재·유료/한도 승인 전 라이브 호출 BLOCKED. L(Ollama `gpt-oss:20b`)과 Control fixture는 READY.

## 2. Git / working tree (measured)

| Item | Value |
|---|---|
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Branch | `main` |
| vs prior auth | Prior: `98a0298` + dirty WT `ac4232bf…` (77 files). Current HEAD is wave1.8 tip; dirty set is Hotfix docs + TTS test only |
| Dirty at stage01 end | `M tests/test_tts_service_contract.py`; untracked hotfix plan/contract/prompts + stage01 docs |

## 3. Environment (Track C)

| Surface | Measured |
|---|---|
| Product Python | `.venv\Scripts\python.exe` 3.13.7 |
| Product `huggingface_hub` | **absent** (expected; optional Voice path) |
| Owned Core Python | `~\.iris-light\agent\iris-agent\venv\…` **absent**; legacy `hermes-agent\venv` **present** |
| Voice Python | `~\.iris-light\voice\venv` / `services/voice_runtime/.venv` **absent** |
| Ollama | `0.40.15`; `gpt-oss:20b` listed |
| GPU | NVIDIA GeForce RTX 5070 Ti, 16303 MiB |
| RAM | 47.06 GB |
| Upstream PIN | `a382af23f4c067d23463b5781958684c2cda82bc` (`vendor/iris-agent-runtime/PIN`) |
| Iris home DB | `~\.iris-light\iris_light.db` present; NVIDIA provider enabled with key (masked only in logs) |
| Prior evidence | `.tmp/wave18-verification/` accessible; `docs/code-review/wave18-*.md` accessible |

Evidence: `.tmp/wave18-hotfix/baseline/env-snapshot.txt`, `ollama-list.txt`, `core-voice-python.txt`, `prior-evidence-access.txt`.

## 4. Model cohort preflight (Track B prep)

| Cohort | ID | Status | Class |
|---|---|---|---|
| Control | deterministic Provider fixture | READY | not a live model |
| L | Ollama `gpt-oss:20b` | READY | local present |
| C | NVIDIA `openai/gpt-oss-20b` | **BLOCKED** | not in GET `/models` (30 ids); no auto-swap |
| F | NVIDIA `nvidia/nemotron-3-ultra-550b-a55b` | **BLOCKED_PENDING_USER_APPROVAL** | in catalog; live chat/stream/tool deferred |

NVIDIA catalog: GET `https://integrate.api.nvidia.com/v1/models` via IRIS Credential Store → ok, count 30. Secrets not logged. Evidence: `.tmp/wave18-hotfix/01/nvidia-models-preflight.json`, `model-cohort-status.json`.

## 5. Defect reproduction snapshot (stage01 scope)

| ID | Reproduced now? | Result |
|---|---|---|
| D-W18-PYTEST-TTS-HF | Yes (red) then fixed | red: `ModuleNotFoundError: huggingface_hub`; green: CachedModelResolveTests 3 PASS; full pytest 1413/3 |
| D-W18-MEMORY-SIP-AV | Not re-run (Qt crash risk) | OPEN → stage 02; prior intermittent; do not CLOSED |
| D-W18-ROUTINE-TEARDOWN-AV | Not re-run | OPEN → 02 |
| D-W18-DELEGATE-LIVE (exit) | Not re-run | OPEN → 02/04 |
| D-W18-CONTEXT-EFFECTIVE | Not re-run | OPEN → 03 |
| D-W18-TODO-HOST-PROOF | Not re-run | OPEN → 04 |
| D-W18-SKILL-REUSE | Not re-run | OPEN → 04 |
| D-W18-GUI-TOOLS-MIXED | Not re-run | OPEN → 04 |
| D-W18-CLEAN-OS | Env absent | BLOCKED (no clean Windows VM) |

## 6. Pytest / TTS

| Command | Exit | Summary |
|---|---|---|
| CachedModelResolveTests (red) | 1 | 2 FAILED — evidence `.tmp/wave18-hotfix/01/pytest-tts-red.txt` |
| CachedModelResolveTests + file (green) | 0 | 3 + 7 passed / 1 skipped — `.tmp/wave18-hotfix/01/pytest-tts-green.txt`, `pytest-tts-file-rerun.txt` |
| `pytest -q tests` | 0 | **1413 passed, 3 skipped** — `.tmp/wave18-hotfix/01/full-pytest.txt` |
| Qwen3-TTS live synth | n/a | Voice venv path absent → UNVERIFIED this stage (`.tmp/wave18-hotfix/01/qwen3-tts-live-note.txt`) |

Product `services/voice_runtime/tts_service.py` **unchanged**. Fix is test-side `sys.modules` fake hub injection.

## 7. Source fingerprint

`.tmp/wave18-hotfix/01/source-fingerprint.json` — per-file SHA-256 of stage-related sources/tests/docs; HEAD + dirty porcelain; reports/logs excluded.

## 8. Stage status

**HOTFIX STAGE 01: PASS (with Track B cloud live deferred / C catalog BLOCKED).**  
Not Wave 2 GO. Stage 02 not started.
