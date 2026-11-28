# Wave 1.8 Independent 15-Gate Results

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-GATES-2026-11-29 |
| 작성일 | 2026-11-29 |
| Source Fingerprint | HEAD `98a029803bfae2fa5c34ef0d1568f38f2f3fa61d` · WT content SHA `ac4232bfaa5258c4eed8a39af55022fe4eadead61deef9c467bb6b7a86cf2777` (77 dirty) |
| Active core | `iris-agent.slot-272facc0f5fd4b6f` · manifest SHA `46505c9e…` |
| Model | `gpt-oss:20b` · Ollama local |
| Python | `.venv\Scripts\python.exe` 3.13.7 |

Gate 이름은 MASTER 08 구조를 유지한다. BLOCKED/UNVERIFIED/PARTIAL은 PASS로 집계하지 않는다.

## Gate matrix

| Gate | 필수 검증 | 실행 명령 / 환경 | 실제 결과 | 최초 실패 | 상태 | Wave2 차단 | 배포 차단 | 잔여 위험 |
|---|---|---|---|---|---|---|---|---|
| 01 Product Execution | 채팅·stream·모델·연결 | FPR contracts + context probe | 계약 PASS; 실효 ctx 4096; 물리삭제/비전거부 UNVERIFIED | — | **PARTIAL** | 예 (context) | 예 | UI가 64000처럼 보이면 오해 |
| 02 Runtime Independence | Owned path, no :8642 | `_check_product_no_gateway_*`, probe :8642 timeout | 계약 PASS; Hermes 호환층 잔존 | — | **PASS** (정상경로) | 아니오 | 아니오 | Reference Home/compat 오용 |
| 03 Memory | 저장·회수·삭제·scope | v18-04 gui-memory | 독립 GUI Memory PASS exit0; handoff sip AV still open | handoff sip | **PARTIAL** | 예 | 예 | intermittent teardown AV |
| 04 Wiki Separation | hash 불변 | v18-04 wiki-hash-invariance | `wiki_unchanged` + SHA recorded PASS | — | **PASS** (this run) | 아니오 | 예 | single-run evidence |
| 05 Functional Absorption | Hermes audit + 필수 동등 | V18-01 + V18-04 | 분류≠패리티; Memory/TTS/Vision/Routine live PASS; skill reuse PARTIAL; status-only not absorbed | skill reuse ToolResult | **PARTIAL** | 예 | 예 | teardown AV + skill reuse |
| 06 Basic Agent Intelligence | Todo/Clarify/Delegate | v18-05 live | Clarify 5/5; Todo 3/5; Delegate functional 5/5 but 2× post-PASS `0xC0000409` | Todo host proof 0 | **FAIL** | 예 | 예 | Todo FAIL; Delegate teardown abort |
| 07 Gateway | auth/SSE/cancel | v18-07 gateway-mcp/sse | PASS (fixture); human deny UNVERIFIED | — | **PARTIAL** | 아니오* | 예 | 사람 GUI 승인 |
| 08 MCP | transport/schema/reconnect | v18-07 + mcp-10 | Headless MCP 10/10; human GUI UNVERIFIED | — | **PARTIAL** | 아니오* | 예 | GUI deny |
| 09 Document & Media | PDF/OCR/TTS/Vision | v18-04 + pytest TTS | live TTS/Vision PASS; routine post-AV; pytest TTS hf FAIL | hf_hub missing | **PARTIAL** | 예 | 예 | suite TTS + teardown AV |
| 10 Composite Task Quality | Headless N/M/X/Shell×10 | validate_wave17 | Native10 MCP10 Mixed10; Shell headless N/A | — | **PARTIAL** | 예 (Shell GUI) | 예 | Shell은 GUI 경로 |
| 11 GUI Stability | GUI×10 grounding | gui-tools-01 | 1회차 PARTIAL: native+mcp ok, mixed assistant timeout 180s; exit 1 | Mixed timeout | **FAIL** | 예 | 예 | MASTER08 GUI 회귀 재발 |
| 12 Compatibility & Regression | full pytest + FPR | pytest tests; fpr13 | **2 FAIL**; FPR contracts 17P/8U | TTS CachedModelResolve | **FAIL** | 예 | 예 | suite green 깨짐 |
| 13 Extensibility | native/MCP/skill | contracts + v18-07 | 계약 PASS; skill live 진행중 | — | **PARTIAL** | 조건부 | 예 | uninstall 공백 |
| 14 Lifecycle | install/update/rollback | owned_lifecycle; Setup hash | isolated PASS; clean OS **BLOCKED** | no VM | **PARTIAL** | 조건부† | 예 | 클린 OS |
| 15 Final Defect Gate | P0=0, 기반 P1=0 | 본 문서 | 기반 P1 다수 | — | **FAIL** | 예 | 예 | GO 불가 |

\* Gateway/MCP 사람 GUI 미실측만으로는 개발 진입을 단독 차단하지 않을 수 있으나, Gate 06/11/12와 결합하면 NO-GO.  
† 클린 OS가 기존 필수 계약이면 단독으로도 개발 Gate 차단. 본 판정은 다른 기반 P1만으로도 NO-GO.

## Evidence index (gates)

- Baseline: `.tmp/wave18-verification/v18-00/`
- Hermes audit: `.tmp/wave18-verification/v18-01/`
- Reliability: `.tmp/wave18-verification/v18-02/`
- Context: `.tmp/wave18-verification/v18-03/`
- Orchestration: `.tmp/wave18-verification/v18-05/`
- Runtime/security: `.tmp/wave18-verification/v18-06/`
- MCP/Gateway: `.tmp/wave18-verification/v18-07/`
- Regression: `.tmp/wave18-verification/v18-08/`
