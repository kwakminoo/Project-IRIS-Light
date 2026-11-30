# Wave 1.8 Hotfix — Agent Reliability (Stage 04)

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-04-AGENT |
| 작성일 | 2026-11-30 |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Goal | Todo host proof, Skill reuse, Mixed GUI, Delegate functional |
| Stage result | **PARTIAL** |
| Next | Stage **05** only after user starts. Do not auto-run |

## 1. 결론

Stage 04는 제품 경로의 두 구현 결함을 닫았다. compact 도구 표면이 `get_state`를 숨기던 문제와, skill 목록 description 유출 + `skill.view` 완료 근거 공백이다. Live L에서 Todo 3/3 PASS, Skill lifecycle PASS. Headless Mixed 2/2 PASS. GUI Mixed는 타임아웃/착지 실패가 남아 PARTIAL이다. Cloud C/F는 01 상태를 유지한다. 최종 GO 금지.

구현 위임: [HF-04 reliability fixes](03ea5ea6-e596-4995-9f15-e9d5f77aa746). 메인이 ambient `get_state` 잔여 구멍과 description 유출을 추가 수정·재검증했다.

## 2. 구조

```
User goal
  → tool_surface.assemble_iris_model_tools (compact @4096)
  → Provider / sidecar tool_request
  → Engine._reply_to_tool_request
  → Speak/Control (get_state | skill.* | local.* | mcp)
  → HostEvidence / completion gate
  → TurnFinished | COMPLETION_UNVERIFIED
  → GUI/DB land
```

이번 단계 분기: compact preferred 선택, skill.view resource 정규화, skill 목록 description, `_explicit_completion_requirement(skill.view)`.

## 3. 결함별 결과

| ID | Classification | Status | Evidence |
|---|---|---|---|
| D-W18-TODO-HOST-PROOF | **IMPLEMENTATION_DEFECT** (tool_surface compact) | **PASS** | Track A 32+ pytest; live todo 3/3 PASS |
| D-W18-SKILL-REUSE | **IMPLEMENTATION_DEFECT** (list leak + view normalize + completion gate) | **PASS** | host_evidence + skill product; live lifecycle PASS |
| D-W18-GUI-TOOLS-MIXED | **MIXED_CAUSE** | **PARTIAL** | Headless 2/2 PASS; GUI mixed-only grounded fail + 180s timeout residual |
| D-W18-DELEGATE-LIVE (functional) | regression OK / exit residual → 02 | **PARTIAL** | pytest delegate 21 PASS; live exit×10 still UNVERIFIED |

### Todo

원인: `context_length<=16384` compact에서 `todo_evidence` 단어가 preferred를 `todo_list`만으로 바꿔 `get_state`를 deferred로 숨김. 모델이 “tool 없음”을 주장하면 ledger token=0.

수정: exact token pin, compact ambient `get_state`, intent 분기 후에도 ambient 유지.

Live: `.tmp/wave18-hotfix/04/todo-live-0{1,2,3}.log` → 3/3 PASS.

### Skill

원인: (1) `skill.view` 잘못된 resource → fail (2) list description에 본문 마커 유출 (3) host `skill.view` 없이 finish 허용.

수정: resource → SKILL.md 정규화, catalog description 분리, explicit skill_view 목표 completion gate.

Live: 첫 시도는 gate가 list-only finish를 거절. description 분리 후 lifecycle PASS (`skill-lifecycle-pass.json`).

### Mixed GUI

Headless Mixed 2/2 PASS (`.tmp/wave18-hotfix/04/headless-mixed/`).
GUI `--mixed-only`: 1회 read=true grounded=false (provider UNKNOWN 후 착지), 1회 180s assistant 미도착 + 종료코드 `0xC0000409`. timeout-only 패치 없음. 단계별 stall 잔여 → 06 재측정.

### Delegate / Clarify

`tests/test_wave18_clarify_product.py` + `test_wave18_delegate_execution.py` **21 passed**. Clarify 계약 보존.

## 4. Track A / B / C

| Track | Result |
|---|---|
| A Control | **PASS** — compact/skill/todo/host_evidence/clarify/delegate focused 53 passed (묶음), `_check_tool_surface` / todo host self-checks ok |
| B Live L | Todo 3/3 PASS; Skill lifecycle PASS; Headless Mixed 2/2 PASS; GUI Mixed PARTIAL |
| B Cloud C/F | **BLOCKED** / pending approval (unchanged) |
| C Env | Ollama L READY; matched-context usable 4096 (stage 03) |

## 5. 변경 파일

| Path | Change |
|---|---|
| `iris/engine/tool_surface.py` | compact ambient get_state; exact `_` tokens; ordered unique |
| `iris/engine/runtime.py` | skill.view completion requirement + evidence text |
| `iris/ui/control_actions/learning.py` | skill.view resource normalize |
| `iris/ui/chat/skill_mcp_dialogs.py` | catalog description ≠ body markers |
| `tests/test_wave18_tool_surface_compact.py` | new |
| `tests/test_wave18_skill_product.py` | normalize + list non-leak |
| `tests/test_wave18_host_evidence.py` | skill.view completion |

Fingerprint: `.tmp/wave18-hotfix/04/source-fingerprint.json`

## 6. 하지 않은 일

- Mixed GUI timeout 상향
- Delegate exit×10 live 재측정 (02 잔여)
- Cloud C/F 호출
- Stage 05+ 착수
- commit/push

## 7. 조치

1. Stage 05는 사용자가 새 세션에서만 시작.
2. GUI Mixed는 06에서 단계 timestamp 재측정.
3. Delegate live exit×10은 02/06 잔여.
