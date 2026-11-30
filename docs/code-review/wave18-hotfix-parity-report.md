# Wave 1.8 Hotfix — Stage 05 Hermes Parity Report

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-S05-PARITY |
| 작성일 | 2026-11-30 |
| 관련 | HF Stage 05; V18-01 independent audit |
| 대상 | PIN `a382af23…` / matrix 202 rows / required product paths |
| 목적 | 분류율과 live parity율을 분리해 재집계하고 문서·증거 불일치를 닫는다 |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` (dirty 01–04 보존) |
| Stage result | **PARTIAL** |

## 1. 결론

202행 disposition 분류율은 여전히 **100%**다. live parity율(status==PASS)은 **0% → 약 2.5%(5/202)**로만 올렸다. PASS는 Skill(T11–T13,D05)과 Todo(T19)에 한정한다. T18은 심볼을 `voice.synthesize; voice.play; voice.tts_status`로 고쳤고 단위·선행 live WAV 증거가 있으나 play 완료가 없어 **PARTIAL**이다. Kanban 문구 15→**14** 정정. UNVERIFIED74는 버킷으로 분류했다. 제품 기본 경로는 :8642를 요구하지 않는다. `legacy_migration_approved`는 변경하지 않았다. GUI Mixed residual 때문에 전체 Hotfix GO / READY FOR INDEPENDENT RE-CERTIFICATION은 아니다.

## 2. Provenance (measured)

| 항목 | 결과 |
|---|---|
| `vendor/iris-agent-runtime/PIN` | `a382af23f4c067d23463b5781958684c2cda82bc` |
| `vendor/iris-agent-core/SOURCE_MANIFEST.json` `upstream_revision` | 동일 → PASS |
| Workspace HEAD | `fed0c882…` + stages 01–04 dirty 유지 |
| `legacy_migration_approved` | 미변경 |

Evidence: `.tmp/wave18-hotfix/05/provenance-pin-check.json`

## 3. Tallies — disposition ≠ status

### Before (stage 05 entry)

| Axis | Value |
|---|---|
| Rows | 202 (R16/T41/X31/D9/P105) |
| Disposition | KEEP2 INTEGRATE24 EXTEND1 REPLACE13 DEFER-W282 DEFER-W33 UNVERIFIED74 ISOLATE3 |
| Status | UNVERIFIED198 PARTIAL4 PASS0 |
| Classification rate | 1.0 |
| Live parity rate | 0.0 |

### After (stage 05)

| Axis | Value |
|---|---|
| Disposition | **unchanged** (DEFER-W2/W3 explicit 유지) |
| Status | UNVERIFIED184 PARTIAL13 PASS5 |
| Classification rate | 1.0 |
| Live parity rate | 5/202 ≈ 0.0248 |

PASS ids: T11, T12, T13, T19, D05.  
PARTIAL ids (after): R02, R09, T09, T10, T18, T20, T21, T22, T24, T25, T40, T41, D02.

Evidence: `.tmp/wave18-hotfix/05/matrix-tallies-before.json`, `matrix-tallies-after.json`

## 4. 구조 (요청 → 기록)

```
Pinned Hermes inventory (PIN/manifest)
  → wave18-hermes-parity-matrix.csv (disposition + status)
       ├─ classification (KEEP/INTEGRATE/…/UNVERIFIED/DEFER-*)
       └─ live status (UNVERIFIED/PARTIAL/PASS) ← evidence_path only
Required product feature
  → matrix ids → iris actions → evidence refs (L1–L7 honesty)
Product runtime
  → SpeakTools / Control / InternalSidecar
  → NOT product-required :8642 ExternalGateway
```

이번 단계가 고친 갈림길: (1) inventory Kanban 수량, (2) T18 iris_source_symbol, (3) 필수 제품 경로 evidence_path 연결, (4) UNVERIFIED74 버킷.

## 5. 코드 리뷰 (경로 지점)

| 지점 | 이번 증상에서 한 일 | 막지 못한/하지 않은 일 |
|---|---|---|
| `wave18-hermes-parity-matrix.csv` | T18 심볼·gap·evidence; Skill/Todo PASS; 필수 경로 PARTIAL 링크 | DEFER-W2/W3 행 재구현 없음; PASS 남용 금지 |
| `wave18-hermes-capability-inventory.md` | Kanban 15→14; TTS 권위 문장 정정 | 전체 inventory 재작성 없음 |
| `tests/test_wave18_voice_synthesis.py` 등 | 재실행 21 passed (증거) | 제품 TTS 코드 변경 없음 |
| Product guards | no-gateway / SpeakTools / no iris-control MCP ok | residual hermes_cli 진단 경로 삭제 없음 |
| `legacy_migration_approved` | 읽기만 | 값 변경 금지 준수 |

## 6. Required product paths

요약은 `.tmp/wave18-hotfix/05/required-product-path-evidence-map.json`.

| Feature | Matrix | Status honesty |
|---|---|---|
| Skill | T11–T13, D05 | PASS (hotfix 04 live) |
| Todo | T19 | PASS (hotfix 04 live ×3) |
| TTS | T18 | PARTIAL (synthesize evid.; play≠completion) |
| Memory/Wiki | T20 | PARTIAL |
| Session search | T21 | PARTIAL (prior live) |
| Clarify / Delegate / Routine | T22 / T24 / T25 | PARTIAL |
| Vision | T09 | PARTIAL (prior live) |
| MCP status | T41 | PARTIAL (status-only) |
| Shell/IDE | T03/T23/R15 | UNVERIFIED (06 GUI Mixed) |
| Gateway product default | D01/D07 + guards | no :8642 required |

## 7. UNVERIFIED74 buckets

| Bucket | Count |
|---|---|
| required_base | 0 |
| optional_feature | 66 |
| needs_investigation | 7 (T15–T17, X06–X08, D08) |
| keep_unverified | 1 (X18 setup_beat) |

required_base=0인 이유: W18 필수 제품 경로는 대부분 INTEGRATE/REPLACE/KEEP disposition이다. disposition UNVERIFIED74는 플러그인·옵션·미실행 활성화 감사 잔여다.

Evidence: `.tmp/wave18-hotfix/05/unverified74-classification.json`

## 8. Residual runtime notes

- GUI Mixed / Shell GUI 반복: stage 04 PARTIAL → **06**
- Delegate/Routine live exit ×10: UNVERIFIED → **06**
- MCP transport / human deny / FPR-13 IDE: **06/07**
- Cloud C/F: BLOCKED / pending approval
- Clean Windows VM: BLOCKED
- External `:8642`는 진단·ISOLATE 잔여; 제품 기본 spawn 가드 PASS

## 9. 개선안 (구조 빈자리만)

1. status PASS를 L4/L5 재실행 없이 올리지 말 것 (이번 단계 준수).
2. UNVERIFIED needs_investigation 7건은 06에서 호출자·활성화만 좁혀 닫을 것.
3. T18 play 완료 검증은 Voice Runtime 관측이 있을 때만 PASS 후보.

## 10. 차용

| 이름 | 가져올 부분 | 이번에 안 가져오는 이유 |
|---|---|---|
| 기존 V18-01 audit | tallies·gap ID | 재감사 골격만; 숫자 재추측 금지 |
| Hotfix 01–04 evidence | Skill/Todo/TTS/Memory 링크 | 재구현 대신 증거 연결 |
| Hermes upstream Kanban/image/computer | — | DEFER-W2 명시; 선행 구현 금지 |

## 11. 조치

1. Tracker·RCA·S05 checkbox·stage-05-handoff 갱신.
2. Stage **06 자동 시작 금지**.
3. 전체 Hotfix는 in progress; READY FOR INDEPENDENT RE-CERTIFICATION 아님.
