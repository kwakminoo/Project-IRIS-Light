# Wave 1.8 Independent Hermes Full Capability & Parity Audit

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HERMES-AUDIT-2026-11-29 |
| 작성일 | 2026-11-29 |
| 관련 | V18-01 |
| 대상 | PIN `a382af23…` / matrix 202 rows |
| 목적 | 분류와 라이브 패리티를 분리해 감사 |

## 1. 결론

원본 PIN·매니페스트·슬롯 baseline은 일치한다. 매트릭스 202행은 모두 disposition이 있으나 **status PASS는 0건**이다. 분류 완료율 100%를 기능 흡수 완료로 읽으면 안 된다. 라이브 기능 패리티율(행렬 status==PASS)은 **0%**다.

## 2. Provenance

| 항목 | 결과 |
|---|---|
| `vendor/iris-agent-runtime/PIN` | `a382af23f4c067d23463b5781958684c2cda82bc` PASS |
| `vendor/iris-agent-core/SOURCE_MANIFEST.json` | 동일 revision PASS |
| Reference Home `hermes-agent` HEAD | PIN 일치 PASS |
| Active core | `iris-agent.slot-272facc0f5fd4b6f` (live `iris-agent` 디렉터리 없음) |
| Workspace HEAD | `98a0298…` + dirty 77 |

Evidence: `.tmp/wave18-verification/v18-01/01-provenance.json`

## 3. Inventory vs upstream

| Metric | Value |
|---|---|
| Matrix rows | 202 (R16 / T41 / X31 / D9 / P105) |
| Plugin yaml @ PIN | 105 |
| Core tools listed | 41, matrix T* exact match |
| Disposition tallies | KEEP2 INTEGRATE24 EXTEND1 REPLACE13 DEFER-W282 DEFER-W33 UNVERIFIED74 ISOLATE3 |
| Status tallies | UNVERIFIED198 PARTIAL4 PASS0 |
| Classification rate | 1.0 |
| Live parity rate (status PASS) | 0.0 |

## 4. Gaps

| ID | Finding | Status |
|---|---|---|
| G-KANBAN-COUNT | Inventory prose “15 Kanban” vs core 14 | **CLOSED** in HF-05 (prose → 14) |
| G-T18-SYMBOL | Matrix `voice.tts_status` vs aliases `voice.synthesize` | **CLOSED** symbols in HF-05 (`voice.synthesize; voice.play; voice.tts_status`); status remains PARTIAL |
| G-CLASS-VS-PARITY | Classification ≠ live parity | PASS distinction |
| G-RESIDUAL-CODE | hermes_cli / :8642 diagnostic paths remain; product no-gateway contracts PASS | PARTIAL residual |
| Status-only | T10 image_generate, T40 computer_use deferred; not absorbed | PASS disposition |

Evidence: `.tmp/wave18-verification/v18-01/` including `hermes-parity-audit-draft.md`

## 5. 조치

1. Wave 2 브리프는 DEFER-W2 82행을 재구현하지 말고 foundation-ready만 갱신한다.
2. INTEGRATE/REPLACE 중 W18 필수 항목의 라이브 status를 PASS로 올리기 전에는 Gate 05를 PASS하지 않는다.
