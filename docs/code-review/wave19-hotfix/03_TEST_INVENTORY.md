# Wave 1.9 Hotfix Phase 01 — Test Inventory

2026-12-02 KST. HEAD `c75b75c`와 작업 중 관찰한 untracked tests를 구분해 정적 전수 목록을 만들었다. `test_wave19_hotfix_phase01.py`는 다른 작업이 조사 도중 추가한 context/benchmark 검사이며 이번 감사의 구현물이 아니다. **전수 목록화와 전수 실행은 다르다.** 아래 상태는 후속 처분 제안이며 PASS/FAIL은 별도 직접 실행 결과만 뜻한다. 실패했다는 이유로 RETIRE를 지정하지 않았다.

## 직접 실행한 검사

Python: `C:/Program Files/Python313/python.exe`, UTF-8, `-B`. subprocess 검사에는 `PYTHONDONTWRITEBYTECODE=1`, `QT_QPA_PLATFORM=offscreen`, 임시 TEMP/TMP/IRIS_ATTACHMENT_LOG_DIR, pytest `-p no:cacheprovider`를 적용했다. 실제 OCR은 설치된 Tesseract를 사용했다. 사용자 DB와 앱/모델은 조작하지 않았다.

| 실행 | 결과 | 의미 |
|---|---|---|
| `python -X utf8 -B -m iris.ui._check_lab_script_dump` | **FAIL**, exit 1, line 93 | 현재 자동 intercept 재도입을 정확히 검출. 기존 parser fixture는 통과한 뒤 제거 계약에서 실패 |
| `python -X utf8 -B -m pytest --collect-only -q -p no:cacheprovider iris/ui/_check_lab_script_dump.py` | **0 collected**, exit 5 | main() 기반 assertions를 pytest가 수집하지 않음. 파일을 명시해도 테스트 0 |
| `iris.ui._check_pdf_page_range` | PASS | 범위 읽기, 미열람 manifest, ID/filename disambiguation 및 tool 연결 |
| `iris.knowledge._check_extraction_cache` | PASS | 캐시 hit/invalidation/options/Vision bypass 등 |
| `iris.system._check_product_no_gateway_spawn` | PASS | 정상 worker에 외부 gateway spawn 경로 없음(소스 계약) |
| `iris.system._check_speaktools_single_authority` | PASS | 정적 최소 guard. 충분한 dispatch 행동 증명으로 간주하지 않음 |
| `iris.infrastructure._check_native_tool_hermes_disabled` | PASS | original registry 차단, 비등록 도구 거절, 모델 self-approval 거절 |
| 문서·store·core pytest 6개 파일 | **47 passed, 5 subtests passed**, 6.36s | 아래 명령 1 |
| browser·email·worker·context·dispatcher·history pytest 7개 파일 | **63 passed**, 1.30s | 아래 명령 2 |

```powershell
python -X utf8 -B -m pytest -q -p no:cacheprovider tests/test_wave18_document_reliability.py tests/test_attachment_store.py tests/test_iris_engine_types.py tests/test_iris_engine_turn_pipe.py tests/test_wave17_control_surface.py tests/test_wave18_tool_surface_compact.py
python -X utf8 -B -m pytest -q -p no:cacheprovider tests/browser/test_browser_registry_sync.py tests/browser/test_browser_intent.py tests/test_email_list_paging.py tests/test_hermes_workers_engine.py tests/test_wave18_context_effective.py tests/test_user_turn_dispatcher.py tests/test_chat_message_parts_persist.py
```

합계 **110 pytest PASS + 5 subtests, 독립 검사 5 PASS, 회귀 재현 1 FAIL**. 추가 임시 probe에서 실제 MainWindow method의 intercept, cloud callback 전달, Worker finished_ok+had_errors, tool ok=true+count=0, char-limit과 page manifest 차이를 관찰했다. 이 probe를 영구 테스트를 새로 추가한 것으로 세지 않았다.

`scripts/run_core_smoke.ps1` 전체는 실행하지 않았다. 실제 control service/home과 접촉할 수 있는 GUI 검사까지 묶여 있고 실행 중인 사용자의 세션을 보존해야 한다. 관련 core unit/contract 검사를 대신 실행했다. 실제 로컬 모델 턴은 런타임을 수정하지 않는 이번 조사에서 실행하지 않았다. 다음 구현 단계에서 runtime을 변경하면 AGENTS.md에 따라 실제 local-model turn이 필수다. 공식 벤치마크 전체 실행은 명시적으로 제외됐다.

## 실행 누락의 구조

- repository에 pytest.ini/pyproject의 수집 설정이나 tracked `.github/workflows`가 없다. `.github`는 PR/issue templates이며 PR checklist는 core smoke **또는** 관련 `_check_*.py`를 권한다.
- core smoke는 startup, gateway setup alias, agent-required, control-scenarios, IDE tile의 5개 모듈을 직접 호출한다. lab 제거 검사와 document checks는 없다.
- `_check_lab_script_dump.py`는 main()에서 assertions를 실행하므로 pytest의 test 함수 발견과 별개다. 현 수집 0을 실제 확인했다.
- 따라서 핵심 회귀 계약이 존재하면서 기본 실행에서 누락될 수 있다. 다만 과거 모든 개발자·모든 CI가 한 번도 실행하지 않았다는 주장은 하지 않는다. 해당 역사적 로그는 UNVERIFIED다.
- 테스트 코드를 새 구현에 맞추어 무조건 green으로 바꾸면 안 된다. lab 금지 assertion은 제품 목표에 맞는 red이며 Phase 02에서 구현을 고쳐야 한다.

## 우선 처분 및 대체 보장

| 자산 | 분류 | 기존 보장 → 후속 보장 |
|---|---|---|
| `_check_lab_script_dump.py` | REWRITE (금지 assertion KEEP) | 라벨형 Python fixture + 문자열 부재 → pytest에서 사용자 실습 요청이 AttachmentWorker/agent에 도달, 지정 폴더/언어 보존, 출력 없음/부분 실패 truthful. legacy parser-only case는 제거 시 별도 평가 |
| `_check_pdf_page_range.py`, `test_wave18_document_reliability.py` | KEEP | 범위/201쪽/OCR/혼합/invalid/deferred 유지. 여러 구간 재조회와 최종 전체 커버리지 사례 추가 |
| `_check_extraction_cache.py`, `test_attachment_store.py`, `test_attachment_pipeline.py` | KEEP | 권한·범위·캐시·ID·형식 보장 유지. cache hit도 미열람을 완료로 바꾸지 않는지 추가 |
| `run_core_smoke.ps1` | REWRITE | 5 smoke → 빠른 기본 contract gate와 명시적 GUI/live gate를 연결. lab 검사가 빠질 수 없는 진입점 |
| `_check_speaktools_single_authority.py` | REWRITE | source 문자열/marker 존재 → 직접·deferred·alias 호출 시 허용 action만 실행되는 행동 계약. 기존 강한 native disabled 검사를 재사용 |
| `_check_gateway_setup_step.py` | MERGE | 이미 `_check_iris_agent_engine_setup_step._main`에 위임. runner는 정본 모듈 사용, 이전 이름의 호환 wrapper는 외부 호출 확인 전 유지 |
| `_check_gateway_legacy_isolated.py` | MERGE | product-no-gateway 모듈의 import 성공만 검사하는 부분은 실제 실행 보장 아님. default parameter/retired script/owned cleanup 독자 negative는 유지 |
| `_check_calendar.py` | REWRITE | 실제 timezone·storage 보장은 유지. 현재 도구가 사용하지 않는 CALENDAR_OP text parser 검사를 current tool action 보장과 분리 |
| `test_chat_scroll.py`, `test_chat_typography.py` | KEEP | 이미 H1 visible DOM·CSS 검사. Wave17 과거 보고서만 보고 RETIRE하면 안 됨 |
| `test_chat_rendering_pipeline.py` | KEEP + 부분 INVESTIGATE | H1 렌더링과 `_log._error_details` 호환 검사를 함께 포함. hidden 위젯 존재가 이 테스트 전체를 무효로 만들지는 않음 |
| `test_hermes_workers_engine.py` | KEEP | 이름과 달리 shared_engine 사용 및 :8642 비의존을 검증. 이름 기반 RETIRE 금지 |
| `test_wiki_original_forced.py`, `test_wiki_save_flow.py` | KEEP | 원본 보존은 사용자 데이터 계약. local shortcut을 바꿀 때도 유지 |
| 신규 execution-history V2 tests | INVESTIGATE (타 작업 소유) | 1999/2000/2001/10000/100000자, 49/50/51/100개, privacy/recording 분리 계약과 document hotfix 통합. 이 감사에서 실행/변경하지 않음 |
| official benchmark adapters/core tests | KEEP | runner의 단위 계약은 계속 유효. 전체 공식 실행·점수 갱신은 제외 |
| legacy Hermes 비교 benchmark runner | INVESTIGATE | 과거 비교 실험과 현재 Native driver를 구분. 역사 결과는 보존하고 current release gate로 자동 승격하지 않음 |
| 완전히 폐기된 기능의 test 전체 삭제 | RETIRE 후보 없음 | 호출자/외부 계약의 제거 증거 없이 삭제 승인하지 않음. 구 calendar parser 부분만 후속 후보 |

## Mock, fixture, GUI, runner, benchmark, 기존 보고서

- `tests/conftest.py`: Qt WebEngine bootstrap과 QApplication. 일반 파일 collect에도 GUI 런타임 의존성이 생김. 무작정 전체 import/실행하지 않았다.
- `tests/test_attachment_pipeline.py:create_fixtures`: temp PDF/Office/text, mocked HTTP 및 이미지/OCR 실패 주입. 정상 parser만 검사하는 lab fixture와 보장 범위가 다르다.
- `iris/knowledge/_ffc05_pdf_fixture.py`: 201쪽 synthetic fixture, 실제 원본 재배포 없이 range/regression 유지에 사용. 현재 React 원본은 외부 파일과 SHA로 식별하고 repo에 복사하지 않음.
- `qa-fixtures/`: 손상 PDF, 여러 포맷 및 folder fixture는 유지. 불완전 자료를 실패시킬 권한/오류 계약용이지 실제 내용 이해 성공의 근거는 아님.
- GUI/E2E `_check_*live`, `scripts/check_*`, browser FakePageDriver, model/HTTP stubs는 자동 분류표에서 식별한다. mock 성공을 live 모델·실제 브라우저 성공으로 표현하지 않는다.
- `scripts/validate_wave17.py`는 고정 BASELINE/MODEL을 가진 당시 inventory/live 도구다. 현재 일반 pytest runner가 아니고 기본 lab 검사를 자동 실행하지 않는다. 현 단계에서는 실행하지 않음.
- `iris/benchmark/{runner,official,native_driver,providers,*_adapter}.py` 및 `tests/test_wave19_*`는 현재 공식 benchmark infrastructure다. `scripts/iris_hermes_bench/{prepare,run_phase,aggregate}.py`는 별도 과거 비교 harness. 전체 공식 benchmark는 돌리지 않았다.
- `docs/code-review/wave17-fc-*`, `wave17-frc06-legacy-test-matrix`, `wave18-legacy-closure`, `wave18-*gate*`, `execution-history-v2/05-test-results`는 역사·타 작업 증거다. 현 실행 결과 110개와 합산하지 않았다.

## 전수 정적 목록의 방법·한계

`git ls-files -c -o --exclude-standard`의 현 파일 집합에서 `tests/**`, `test_*`, `_check_*`, `check_*` 코드 파일을 목록화했다. Python은 AST로 docstring/test 함수/assert/import/fixture/mock/skip을 스캔했다. 별도로 제품 모듈 안 `__main__`+assert가 있는 self-check **후보**도 수집했다. 이름 없는 self-check 후보에는 sidecar처럼 실제 프로그램인 항목도 섞이므로 실행 승인을 뜻하지 않는다. fixture/runner는 추가 목록으로 다룬다.

각 파일을 아래 표에 기록한다. `KEEP`는 현재 계약과 관련되어 보존하는 제안이지 이번 실행 PASS라는 뜻이 아니다. `INVESTIGATE`는 삭제 보류 및 후속 사람/동적 검증 필요를 뜻한다. 비핵심 영역까지 모두 live 검증했다고 주장하지 않는다. 테스트 수는 AST의 `test_*` 정의 수이며 parametrization/subtest의 실제 실행 개수와 다르다.

### 파일별 목록


집계: 명명된 테스트/검사 파일 **504개** (INVESTIGATE 44, KEEP 455, MERGE 2, REWRITE 3); 내장 self-check 후보 **115개**. KEEP는 삭제하지 않고 보존한다는 보수적 권고이며, 모든 assertion의 현재 적합성을 동적 확인했다는 의미가 아니다.

| 파일 | 분류 | test 정의 / assert | 정적 표식 | 기존 보장/주제 | 근거·후속 |
|---|---|---:|---|---|---|
| `integrations/showui-aloha/Aloha_Act/scripts/test_aloha_run.py` | INVESTIGATE | 1 / 0 | - | test_generate_action | 환경/범위/외부 효과 확인 후 gate 편입 |
| `integrations/showui-aloha/Aloha_Act/scripts/test_autogui.py` | INVESTIGATE | 2 / 0 | - | test_animations, test_pyautogui_basic_demo | 환경/범위/외부 효과 확인 후 gate 편입 |
| `integrations/showui-aloha/Aloha_Act/scripts/test_executor_from_action.py` | INVESTIGATE | 0 / 0 | - | Test runner for the local executor that accepts: | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/apps/_check_app_consent.py` | KEEP | 0 / 28 | fixture,Qt | App Host consent store + open gate. | 현 계약 보존; 실행 미확인 |
| `iris/apps/_check_app_directory.py` | KEEP | 0 / 29 | mock,fixture | Phase 4b: App Directory registry (list / search / install persist). | 현 계약 보존; 실행 미확인 |
| `iris/apps/_check_app_mention.py` | KEEP | 0 / 13 | fixture | Unit 3: @app:<id> mention parse / resolve. | 현 계약 보존; 실행 미확인 |
| `iris/apps/_check_app_recommend.py` | KEEP | 0 / 6 | - | App recommendations from composer context (lexical overlap). | 현 계약 보존; 실행 미확인 |
| `iris/apps/_check_chat_app_offer.py` | KEEP | 0 / 17 | fixture | P0: ChatAppOffer domain types. | 현 계약 보존; 실행 미확인 |
| `iris/browser/_check_bridge_frames.py` | KEEP | 0 / 0 | Qt | _check_bridge_frames | 현 계약 보존; 실행 미확인 |
| `iris/browser/_check_bridge_snapshot.py` | KEEP | 0 / 0 | Qt | _check_bridge_snapshot | 현 계약 보존; 실행 미확인 |
| `iris/browser/_check_intent.py` | KEEP | 0 / 69 | - | Self-check: intercept gone, gate stays a bool, POST teaches browser.*, wrap is structural. | 현 계약 보존; 실행 미확인 |
| `iris/config/_check_iris_agent_policy_settings.py` | KEEP | 0 / 7 | - | Iris Agent policy owns canonical product settings and environment names. | 현 계약 보존; 실행 미확인 |
| `iris/config/_check_iris_agent_settings_names.py` | KEEP | 0 / 2 | - | Canonical Iris Agent settings and environment names only. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_agent_entry_owned.py` | KEEP | 0 / 10 | - | ACO-P3: agent_entry exposes AIAgent without binding product to Hermes internals. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_app_ui_event.py` | KEEP | 0 / 20 | mock | App UI turn event: NDJSON parse, meta helper, worker signal. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_billing_fail.py` | KEEP | 0 / 9 | - | Billing and typed model budget failures reach the IRIS failure path. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_cancel_propagation.py` | KEEP | 0 / 9 | mock,fixture | Cancel must reach running work, not only clear the UI busy flag. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_ensure_ready_ollama_options_guard.py` | KEEP | 0 / 8 | mock,fixture | Product Engine.ensure_ready must apply Ollama options guard before spawn. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_external_app_ui.py` | KEEP | 0 / 41 | fixture | Phase 4d: external MCP ui:// resource hook. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_iris_agent_sidecar_only.py` | KEEP | 0 / 10 | mock | Unit 2 — Product engine source is InternalSidecar only. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_post_turn_end_stall.py` | KEEP | 0 / 15 | fixture | Host must get done/fail soon after Hermes logs Turn ended, even if run_conversation hangs. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_shell_assist_nudge.py` | KEEP | 0 / 13 | - | Self-check: shell assist nudge fires once on ok shell, skips failures, appends hint. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_sidecar_app_ui_emit.py` | KEEP | 0 / 12 | - | Sidecar tool.completed with _meta.ui emits t=app_ui. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_sidecar_utf8.py` | KEEP | 0 / 8 | - | Sidecar NDJSON hangul survives when parent env lacks PYTHONUTF8. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_tool_surface.py` | KEEP | 0 / 16 | - | Iris eager tool surface keeps terminal visible and defers search_files. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_tool_use_line.py` | KEEP | 0 / 24 | - | Tool progress callbacks become one branded line, or no line. | 현 계약 보존; 실행 미확인 |
| `iris/engine/_check_turn_idle.py` | KEEP | 0 / 8 | mock | Sidecar turn idle budget must outlast long tool-arg generations. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_absorbed_tool_aliases.py` | KEEP | 0 / 90 | - | Self-check: absorbed Hermes tool name → Iris Control action registry. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_absorbed_tool_wire.py` | KEEP | 0 / 120 | - | Wire: model-visible schemas use Hermes-familiar Iris names; install drops CORE. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_api_model_eol_loop.py` | KEEP | 0 / 7 | - | EOL(410) 모델 선택 시 재검증 루프가 끊기는지 — 순수 로직만. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_ffc03_residual_absorb.py` | KEEP | 0 / 36 | - | FFC-03 Unit 5 — residual Hermes STRIP closes with honest Native paths. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_local_model_catalog.py` | KEEP | 0 / 31 | - | Self-check for local_model_catalog (registry + join helpers). | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_local_vision_delete.py` | KEEP | 0 / 11 | - | local_vision.delete_model contract (no live Ollama unless IRIS_LIVE_OLLAMA=1). | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_model_blurb_ko.py` | KEEP | 0 / 10 | - | model_blurb_ko display helper self-check (no network). | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_model_roster.py` | KEEP | 0 / 62 | - | Domain self-check for model_roster (parse / tier / sync / retire). | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_model_roster_persist.py` | KEEP | 0 / 22 | - | Adapter self-check: list_model_entries + ApiProvider.model_meta round-trip. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_native_tool_binding.py` | KEEP | 0 / 23 | mock,fixture | Wave 1.3: trusted native binding snapshot and parent validation. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_native_tool_hermes_disabled.py` | KEEP | 0 / 31 | - | Product sidecars must never dispatch through the original registry. | 이번 실행 PASS; 현재 계약 유지 |
| `iris/infrastructure/_check_provider_resolve.py` | KEEP | 0 / 34 | - | Base URL·인증 실측 해석 self-check — urlopen을 가짜 응답 테이블로 대체함. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_pull_progress_throttle.py` | KEEP | 0 / 4 | - | pull_model on_progress throttle: verifying (pct None) must not flood. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_speak_surface_shell.py` | KEEP | 0 / 23 | - | TDD: IDE Companion hard-hides shell.run; model sees terminal not shell_run. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_tool_contract.py` | KEEP | 0 / 91 | - | U02 / W11-E — Unified Tool Contract over SpeakAllowlist / SpeakTools (SSOT). | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_tool_json_as_content.py` | KEEP | 0 / 10 | - | Fail-closed: tool-call shaped assistant text must not become final chat content. | 현 계약 보존; 실행 미확인 |
| `iris/infrastructure/_check_unified_runtime_baseline.py` | KEEP | 0 / 20 | - | U00 — Unified Agent Runtime baseline inventory (regenerable, HEAD-independent). | 현 계약 보존; 실행 미확인 |
| `iris/knowledge/_check_extraction_cache.py` | KEEP | 0 / 16 | mock,fixture | FFC-05 extraction cache self-check (DESIGN §5). | 이번 실행 PASS; 현재 계약 유지 |
| `iris/knowledge/_check_grid_extract.py` | KEEP | 0 / 17 | fixture | P1 grid_extract 자검 — 픽스처에서 전경·십자 커널 JSON 재현. | 현 계약 보존; 실행 미확인 |
| `iris/knowledge/_check_ocr_cancel.py` | KEEP | 0 / 5 | mock,fixture | OCR cancel mid-subprocess → EXTRACTION_CANCELLED + proc.kill. | 현 계약 보존; 실행 미확인 |
| `iris/knowledge/_check_wiki_filing.py` | KEEP | 0 / 26 | fixture | 위키 분류·색인·특성·링크 자검. 임베더는 스크립트 벡터다. | 현 계약 보존; 실행 미확인 |
| `iris/mcp/_check_multiserver_reconnect.py` | KEEP | 0 / 13 | fixture | Runnable MCP multi-server, serialization, and reconnect contract. | 현 계약 보존; 실행 미확인 |
| `iris/mcp/_check_schema_refuse_after_approval.py` | KEEP | 0 / 6 | mock,fixture | FRC-04B: after human approve, schema fingerprint mismatch must refuse. | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_agent_log_activity.py` | KEEP | 0 / 17 | - | agent.log → Live Activity 필터·truncate 자검. | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_chat_code_exec.py` | KEEP | 0 / 8 | Qt | P2 chat.exec_python 자검 — matplotlib PNG + 채팅 markdown 렌더. | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_chat_ownership.py` | KEEP | 0 / 27 | - | ChatSession·ChatTurnGate 소유권 자검. Qt 없음. | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_clarify_manage_host.py` | KEEP | 0 / 23 | - | FFC-03 Unit 4c — clarify.manage host wire (GUI answer → one-use ticket). | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_clarify_wait.py` | KEEP | 0 / 15 | - | FFC-03 — Clarify await/resume state machine. | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_delegate_manage_host.py` | KEEP | 0 / 20 | - | FFC-03 Unit 4d — delegate.manage host wire (grant reject + Engine.fork factory). | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_delegate_session.py` | KEEP | 0 / 20 | - | FFC-03 — Delegation session domain (grants, depth, concurrency, cancel, aggregate). | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_ocr_fast_path.py` | KEEP | 0 / 1 | - | Image extract tries local OCR before vision LLM. | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_todo_manage_host.py` | KEEP | 0 / 19 | fixture | FFC-03 Unit 4b — todo.manage host wire (upsert → mint → complete). | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_tool_force.py` | KEEP | 0 / 28 | fixture | ToolForcePolicy 자검 — required 플래그·respond unwrap·사이드이펙트 정직. | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_turn_todo_evidence.py` | KEEP | 0 / 12 | - | FFC-03 — Todo completion requires host-attested evidence (session store). | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_turn_todo_host_attest.py` | KEEP | 0 / 15 | fixture | FFC-03 — host-attested TurnTodo completion (no model-forged proof). | 현 계약 보존; 실행 미확인 |
| `iris/runtime/_check_turn_verify.py` | KEEP | 0 / 37 | - | VerifyTurn 골격 자검. | 현 계약 보존; 실행 미확인 |
| `iris/storage/_check_brand_roster_sync.py` | KEEP | 0 / 32 | - | Brand listing sync helper: retire/confirm_missing/price refetch/410 without network. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_agent_readable_headers.py` | KEEP | 0 / 0 | - | 패키지 __init__ 이 Agent-readable 네 키를 가지는지 확인한다. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_archify_render.py` | KEEP | 0 / 15 | - | archify_render 자검 — Node 미설치 명시 실패 / IR 1건 HTML 생성 / 깨진 IR의 diagnostics. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_bind_project_run_argv.py` | KEEP | 0 / 14 | fixture | project.run argv binding: python/py → project interpreter; node/pip unchanged. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_bound_inspect.py` | KEEP | 0 / 19 | fixture | bound_inspect capsule self-check. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_bridge_resolve_env.py` | KEEP | 0 / 5 | fixture | IRIS_BRIDGE_RESOLVE_CHECK가 부모에 있어도 브리지는 listen 한다. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_bridge_resolve_path.py` | KEEP | 0 / 2 | fixture | 브리지 resolvePath. 서버를 열지 않는다. --resolve-check 만 실행한다. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_browser_hermes_play.py` | KEEP | 0 / 1 | - | Live Hermes play check. Not a unit stand-in. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_browser_scenarios.py` | KEEP | 0 / 33 | Qt | Browser automation scenarios — fixture mode (default) or IRIS_BROWSER_LIVE=1. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_build_run_shell.py` | KEEP | 0 / 15 | - | project.run string command = Cursor shell mode (no shlex → & 'cd' bug). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_control_http_contract.py` | KEEP | 0 / 32 | mock | 컨트롤 HTTP 경계. 임시 포트만 사용하고 ~/.iris-light 는 쓰지 않는다. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_elevate_singleton_order.py` | KEEP | 0 / 10 | - | elevate / singleton / venv-stub launch contracts. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_engine_speak_tools_unit3.py` | KEEP | 0 / 25 | - | Unit3 — engine/speak bind: IRIS_ENGINE_TOOLS is SpeakTools, not MCP triple. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_execution_context.py` | KEEP | 0 / 51 | fixture | HF-03 — Turn-frozen Trusted ExecutionContext. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_execution_policy.py` | KEEP | 0 / 43 | fixture | U03 — Unified Execution Policy. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_execution_runtime.py` | KEEP | 0 / 104 | fixture | U05 / W11-G — Unified Execution Runtime (process-centric runs). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_ffc05_agent_recovery.py` | KEEP | 0 / 44 | fixture | FFC-05 Agent execution reliability — code-level contracts (no live 10× model). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_file_patch_engine.py` | KEEP | 0 / 94 | fixture | U06 — File & Patch Engine. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_foundation_data.py` | KEEP | 0 / 13 | fixture | Disposable pre-migration data and extension used by the owned-slot check. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_fpr13_runner.py` | KEEP | 0 / 0 | - | FPR13 evidence by layer, using existing Iris checks and verify-iris diagnostics. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_gateway_legacy_isolated.py` | MERGE | 0 / 5 | - | ACO-P6: product default must not require :8642 gateway spawn. | 정본 검사로 통합; 독자 negative 유지 |
| `iris/system/_check_gateway_retired_product_surface.py` | KEEP | 0 / 20 | - | Unit 3 — Product surface no longer treats :8642 ExternalGateway as product. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_gateway_setup_step.py` | MERGE | 0 / 0 | - | Deprecated alias — product setup uses engine ensure_ready, not :8642 gateway. | 정본 검사로 통합; 독자 negative 유지 |
| `iris/system/_check_gateway_webhook_connector.py` | KEEP | 0 / 16 | mock,fixture | Runnable contract for signed Gateway webhook connectors. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_github_extension_install.py` | INVESTIGATE | 0 / 67 | mock,fixture | GitHub MCP/Skill 설치 실행 경로 검증. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/system/_check_gui_singleton.py` | KEEP | 0 / 7 | - | 두 번째 GUI 획득은 실패해야 한다 (control 서버 이중 기동 방지). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_hermes_computer_use_enabled.py` | KEEP | 0 / 10 | - | Hermes api_server computer_use 활성 + terminal/browser 비활성 계약 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_hermes_gateway_diagnostics.py` | KEEP | 0 / 18 | mock,fixture | Hermes gateway 진단(G1~G10) 자검 — pytest 없이 바로 실행. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_hermes_terminal_disabled.py` | KEEP | 0 / 4 | - | Hermes 내장 terminal/browser toolset 비활성 계약 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_hermes_update.py` | KEEP | 0 / 4 | fixture | Check engine updates against the packaged manifest without a Git checkout. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_ide_link.py` | KEEP | 0 / 53 | - | 연번 14 — 명령과 편집기 상태를 나누는 IdeLink. 라이브 상태파일은 쓰지 않는다. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_ide_new_window.py` | KEEP | 0 / 32 | - | 자검: IDE 새 창 식별·generic title 문맥·Agents 제외. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_absorbed_toolsets.py` | KEEP | 0 / 27 | fixture | Absorbed Hermes toolsets overlay: terminal/browser/file/web emptied. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_active_docs.py` | KEEP | 0 / 2 | - | Current product docs must use canonical Iris Agent identifiers. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_api_rename.py` | KEEP | 0 / 11 | - | Unit A — Hermes product API symbols renamed to Iris Agent (no shims). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_cli_rename.py` | KEEP | 0 / 31 | fixture | F3 — rename overlay materializes real iris_agent_cli; hermes_cli becomes reverse shim. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_cli_shim.py` | KEEP | 0 / 15 | fixture | F2 — install overlay plants iris_agent_cli / iris_cli shims over hermes_cli. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_engine_setup_step.py` | INVESTIGATE | 0 / 9 | - | Iris Agent engine setup step — ensure_ready only (no :8642 spawn). | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/system/_check_iris_agent_facade.py` | KEEP | 0 / 29 | - | Unit 5/6/7 — public ''iris.agent'' façade (≤10 exports) + primary call-site names. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_home_phase4.py` | KEEP | 0 / 36 | fixture | Phase 4: 제품 홈·마이그레이션·채팅 정본·핀 계약 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_install_overlay_before_sync.py` | INVESTIGATE | 0 / 6 | - | _finish_staged_install applies Iris Agent baseline overlays before uv sync. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/system/_check_iris_agent_inventory_freeze.py` | KEEP | 0 / 2 | - | Unit 0/7 — Freeze C vs B inventory (Iris↔Hermes unification). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_no_compat_aliases.py` | KEEP | 0 / 7 | - | Public runtime symbols use Iris Agent names only. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_owned_install.py` | INVESTIGATE | 0 / 17 | fixture | ACO-P5: Iris Agent install defaults to vendor/iris-agent-core → live iris-agent. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/system/_check_iris_agent_package_identity.py` | KEEP | 0 / 20 | fixture | F1 — install overlay renames live pyproject package identity to iris-agent. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_phase5_merge.py` | KEEP | 0 / 8 | - | Phase 5 Merge decision self-check. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_phase5_prove0.py` | KEEP | 0 / 19 | Qt | Phase 5 Prove 0: agent-loop stand-in on a worker thread, no QWidget. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_phase5_prove1.py` | KEEP | 0 / 28 | Qt | Phase 5 Prove 1: worker→UI is signal-only; no UI block; slot exceptions contained. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_phase5_prove2.py` | KEEP | 0 / 40 | Qt | Phase 5 Prove 2: no-console on agent path + exception containment (no kill). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_phase5_prove3.py` | KEEP | 0 / 38 | Qt | Phase 5 Prove 3: hot-restart substitute (host survives; worker replace) + pin. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_product_residue.py` | KEEP | 0 / 4 | - | Fail if Iris product code still exposes Hermes-named APIs / step ids. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_repo_dir.py` | KEEP | 0 / 19 | fixture | iris_agent_repo_dir resolve policy self-check. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_runtime_entry.py` | KEEP | 0 / 3 | - | Iris-owned sidecar entrypoint contract. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_runtime_phase1.py` | KEEP | 0 / 20 | fixture | Phase 1 Iris Agent 기준선 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_supervisor_phase4b.py` | KEEP | 0 / 23 | - | Phase 4b / §10.1 gate 4: Iris Agent supervisor ensure 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_tool_registry_phase2.py` | KEEP | 0 / 22 | - | Phase 2.1 Iris Agent tool registry 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_tool_registry_phase2_2.py` | KEEP | 0 / 26 | - | Phase 2.2 Iris Agent tool registry 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_tool_registry_phase2_3.py` | KEEP | 0 / 30 | - | Phase 2.3 Iris Agent speak-path tool wire 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_tool_registry_phase2_4.py` | KEEP | 0 / 40 | - | Phase 2.4 Iris Agent native wiki.search + SpeakTools path 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_agent_tool_registry_phase2_5.py` | KEEP | 0 / 63 | - | Phase 2.5 / §10.1 gate 1 — product seed path all-native 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_control_mcp_compat_live.py` | INVESTIGATE | 0 / 6 | mock,fixture | COMPAT env must not re-register iris-control MCP (complete removal). | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/system/_check_iris_ide_bridge.py` | KEEP | 0 / 28 | fixture | Live IRIS IDE bridge integration (standalone Node process) — honesty contracts. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_ide_bridge_nav.py` | KEEP | 0 / 18 | Qt | IRIS IDE 브리지 내비게이션 회귀 게이트 — 총괄표 #1 (+ #3 설치본 확인). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_ide_bridge_state.py` | KEEP | 0 / 22 | fixture,Qt | IRIS IDE 브리지 상태연동 자체점검 — 총괄표 #1·#2·#3. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_ide_ffmpeg_stub.py` | KEEP | 0 / 31 | - | Assert @theia/ffmpeg stub / native bypass helpers exist (no VS C++ required). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_ide_live.py` | INVESTIGATE | 0 / 6 | fixture | Live IRIS IDE runtime start/stop when installed. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/system/_check_iris_ide_marketplace.py` | KEEP | 0 / 4 | - | IRIS IDE marketplace wiring — package manifest + Open VSX router. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_ide_runtime.py` | KEEP | 0 / 12 | mock,fixture | IRIS IDE runtime unit checks. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_iris_shell.py` | KEEP | 0 / 17 | - | TDD: Iris Shell scoped exec (no console window) + home cwd guard. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_owned_lifecycle.py` | KEEP | 0 / 13 | - | L6 live core lifecycle in an isolated home with an installed local Ollama model. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_owned_live_hello.py` | INVESTIGATE | 0 / 3 | mock | Live Owned HELLO — no IRIS IDE / Cursor companion. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/system/_check_owned_live_shell.py` | INVESTIGATE | 0 / 1 | mock | Owned sidecar + local model + normal SpeakTools and shell action (L3). | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/system/_check_process_manage.py` | KEEP | 0 / 88 | fixture | FPR-02 — process.manage start XOR + run_id round-trip contract. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_product_no_gateway_spawn.py` | KEEP | 0 / 7 | - | Unit 2 — Product callers must not spawn/restart :8642 Hermes gateway. | 이번 실행 PASS; 현재 계약 유지 |
| `iris/system/_check_product_no_iris_control_mcp.py` | KEEP | 0 / 55 | mock,fixture | Unit A — product sync never registers iris-control MCP (no COMPAT escape). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_product_ready_no_gateway.py` | KEEP | 0 / 10 | - | Unit 1 — ProductReady is EngineReady(InternalSidecar), not :8642 gateway. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_project_delete.py` | KEEP | 0 / 16 | mock,fixture | project.delete 안전 삭제·OFF_UI 계약. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_project_run_status.py` | KEEP | 0 / 13 | - | project.run status mapping: running / ok / failed from terminal log parse. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_request_approval.py` | KEEP | 0 / 30 | - | U03 — request-scoped approval ledger contracts. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_run_env.py` | KEEP | 0 / 12 | - | W11-A — scrubbed child env for Execution Runtime / shell hot paths. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_run_path_runtime_wire.py` | KEEP | 0 / 27 | fixture | W11-C — project.run / shell.run wired to Execution Runtime. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_speak_tools_no_mcp_seed_path.py` | KEEP | 0 / 11 | mock,fixture | Step3 — SpeakTools seed/wiki path works with iris-control MCP absent. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_speak_tools_phase4.py` | KEEP | 0 / 45 | - | Unit2 — SpeakAllowlist / SpeakTools (PHASE4 grants) 자검. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_speaktools_single_authority.py` | REWRITE | 0 / 5 | - | ACO-P4: Sidecar drops Hermes builtins; SpeakTools are the model-visible tools. | 이번 실행 PASS; 보강 필요 |
| `iris/system/_check_uv_probe_boost_no_editable.py` | KEEP | 0 / 8 | fixture | uv sync 성공 후 editable pip 금지 (현재 _finish_staged_install API). | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_uv_probe_boost_only.py` | KEEP | 0 / 7 | fixture | uv sync 성공 후 probe miss → boost만, pip install -e . 금지. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_workspace_environment.py` | KEEP | 0 / 82 | fixture | U04 / W11-D / FPR-04 — Workspace Environment Manager. | 현 계약 보존; 실행 미확인 |
| `iris/system/_check_workspace_shell_sync.py` | KEEP | 0 / 9 | - | U09 — product run paths share WorkspaceEnvironmentResolver / build_child_env. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_agent_confirm_path.py` | KEEP | 0 / 84 | - | Agent confirm path: off-UI shell.run, unbounded UI confirm timeout, card gate prefer. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_agent_turn_tools.py` | KEEP | 0 / 20 | fixture | Hermes가 켜져 있으면 채팅 의도 6종은 모델 도구로 간다. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ai_hub.py` | KEEP | 0 / 58 | - | AI Hub 셸 계약 — 헤더 아이콘, 설정에서 LLM 분리, 허브 다이얼로그. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_api_providers.py` | KEEP | 0 / 12 | fixture | API providers + OpenAI compat + 라우팅 id self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_app_update.py` | KEEP | 0 / 12 | Qt | 앱 업데이트 프롬프트·상태 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_attachment_prefetch.py` | KEEP | 0 / 7 | - | Composer prefetch fingerprint + worker path ordering. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_bound_work_root.py` | KEEP | 0 / 9 | mock,fixture | Bound IDE workspace = sole write/run root. sticky profile.project_root 금지. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_calendar.py` | REWRITE | 0 / 9 | fixture | ponytail: calendar storage / agent op / holiday cache self-check. | 상단 대체 보장표 참조 |
| `iris/ui/_check_chat_block_parser.py` | KEEP | 3 / 23 | - | chat_block_parser — 펜스 경계 청크 분할·점진 파싱 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_blocks.py` | KEEP | 0 / 0 | - | chat_blocks / chat_renderer 자검 — iris.ui.chat._check_chat_blocks 위임. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_citations_spacing.py` | KEEP | 0 / 6 | Qt | 채팅 인용 칩 + 메시지 간 빈 줄 가독성 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_full_view.py` | KEEP | 0 / 0 | - | 채팅 높이 조절 자검 — iris.ui.chat._check_chat_resize 위임. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_images.py` | KEEP | 0 / 16 | Qt | 채팅 인라인 이미지(마크다운 → HTML → 라이트박스) 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_landing_contract.py` | KEEP | 0 / 43 | mock,Qt | 채팅 착지 계약: 스트림 5xx 복구 뒤 TurnFinished 텍스트가 DB에 남고 user는 유지. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_render_ide_trigger.py` | KEEP | 0 / 15 | - | 연번 11 자검 — IDE 개방 트리거(도구 호출)와 채팅 표시(렌더러)의 계층 독립성. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_sessions.py` | KEEP | 0 / 39 | fixture,Qt | 대화 세션 UI 자검 — CHATS 패널 · 트랜스크립트 복원 · 사이드바 배치. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_set_title.py` | KEEP | 0 / 9 | mock | TDD: chat.set_title Control action renames the active (or id) session. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_stop_button.py` | KEEP | 0 / 15 | Qt | 전송↔정지 버튼 토글 자검 (생성 + 타이핑/TTS 제시). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_switch_shortcut.py` | KEEP | 0 / 47 | Qt | Ctrl+Tab 채팅 목록 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chat_typing_anchor.py` | KEEP | 0 / 0 | - | Shared main/IDE scrolling regression check (wheel, drag, typing and streaming). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_chip_pdf_enrich.py` | KEEP | 0 / 14 | fixture | 칩 PDF OCR·하이브리드·content.extract 보강 self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_content_extract.py` | KEEP | 0 / 13 | fixture | ponytail: content_extract + wiki import self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_control_action_split.py` | KEEP | 0 / 48 | mock,fixture | 연번 12 — 액션 이름·계약은 같고 등록만 기능별로 나뉘었는지. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_control_scenarios.py` | KEEP | 0 / 1 | - | 10 scenario smoke tests for Iris Control Surface (+ MCP bridge reachability). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_conversation_switch_cancel.py` | KEEP | 0 / 48 | Qt | 생성 중 대화 전환 — 워커는 계속되고, 토큰은 그 대화에만 붙는다. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_diagram_card.py` | KEEP | 0 / 15 | fixture | 채팅 다이어그램 카드 자검. WebEngine은 만들지 않는다. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_emulator_adb.py` | INVESTIGATE | 0 / 13 | - | 에뮬레이터 adb 헬퍼 스모크 (에뮬 없어도 dry-run). | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/ui/_check_ffc05_pdf_201p.py` | KEEP | 0 / 18 | fixture | FFC-05 Document L2: 201-page PDF page-range extract (no live model / L4). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_file_write_claim.py` | KEEP | 13 / 3 | fixture | 파일 쓰기 환각 방지 — 경로·펜스·완료 게이트·사진 파이프. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_fpr_product_gui.py` | KEEP | 0 / 24 | mock,fixture,Qt | Isolated GUI checks for the product MainWindow and its normal Control Surface. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_hermes_required.py` | KEEP | 0 / 9 | mock,Qt | 에이전트 필수 계약 — 설정 UI·컨트롤 액션으로 끌 수 없음을 확인함. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_hermes_update.py` | KEEP | 0 / 7 | Qt | Hermes 업데이트 채팅 프롬프트 자검. 실제 업데이트는 호출하지 않는다. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_hermes_user_branding_p4.py` | KEEP | 0 / 17 | - | P4 — 사용자·에이전트 노출 핫패스에서 Hermes/헤르메스 브랜드 0. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_history_handoff.py` | KEEP | 0 / 12 | fixture,Qt | 실제 MainWindow로 History 기록 → 모델 전환 → 맥락 이관을 한 번 돌려 본다. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ide_coding_samples.py` | KEEP | 0 / 0 | fixture | IDE vibe coding smoke: gugudan / tetris / mini website write+run. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ide_companion_windows.py` | KEEP | 0 / 3 | Qt | Companion 복귀 시 orphan 흰 창이 생기지 않는지 자검 (경량). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ide_control_scenarios.py` | KEEP | 0 / 1 | - | IDE / project 시나리오 10개 — 기대 vs 실제 리포트. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ide_request_tools.py` | KEEP | 0 / 33 | fixture | PDF 도구·설치 범위·마켓플레이스 VSIX·IDE 위키 기록 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ide_run_python.py` | KEEP | 0 / 14 | fixture | IDE ▶ 가 워크스페이스 .venv python 을 쓰는지 계약 검사. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ide_scenarios_v2.py` | KEEP | 0 / 0 | - | 시나리오 10개 — 폴더 전환·유사 매칭·구구단 스캐폴드. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ide_workspace_sync.py` | KEEP | 0 / 17 | mock,fixture | Phase2: work_root ↔ bound IDE workspace 자동 맞춤 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_agent_product_docs_brand.py` | KEEP | 0 / 1 | - | 제품 문서가 Iris Agent 정본을 쓰는지 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_agent_rules_brand.py` | KEEP | 0 / 1 | - | 활성 .cursor/rules 제품 문구가 Iris Agent인지 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_agent_settings_phase3.py` | KEEP | 0 / 6 | Qt | Phase 3 — 설정 UI에서 Hermes 클라이언트 껍질 필드가 코드로 삭제됐는지 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_agent_vault_brand.py` | KEEP | 0 / 8 | - | Obsidian vault Iris Agent 브랜드 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_branding_product_copy.py` | KEEP | 0 / 0 | - | Product-path string literals must not present Hermes as the Iris brand. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_branding_user_strings.py` | KEEP | 0 / 0 | - | User-visible Hermes branding must not appear in Iris UI product strings. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_branding_worker_aliases.py` | KEEP | 0 / 0 | - | Product UI code should import IrisAgent* worker names, not Hermes* class names. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_ide_branding.py` | KEEP | 0 / 5 | - | Phase5: 일상 UI 사용자 카피에 Theia 제품 노출 0 (NOTICE/LICENSE·식별자 제외). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_ide_companion_tile.py` | KEEP | 0 / 64 | Qt | IRIS IDE companion 80:20 — 컬럼 내부 구체 배경 + 타일 계약. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_ide_settings.py` | KEEP | 0 / 3 | Qt | IRIS IDE settings UI checks. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_ide_setup.py` | INVESTIGATE | 0 / 5 | - | Setup protocol IRIS IDE optional checks. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/ui/_check_iris_ide_window.py` | KEEP | 0 / 30 | Qt | IRIS IDE window smoke check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_pdf_viewer.py` | KEEP | 0 / 21 | - | Assert Iris PDF viewer wiring (sources + bundle markers + vendor assets). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_routines.py` | KEEP | 0 / 27 | fixture,Qt | 실제 MainWindow 로 IRIS 칸 + 루틴 한 바퀴. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_shell_action.py` | KEEP | 0 / 25 | - | TDD: shell.run is SpeakTools-visible and maps to an Iris Shell chat card. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_iris_startup.py` | KEEP | 0 / 1 | Qt | IRIS GUI startup smoke — fast MainWindow init, no WebEngine at boot. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_lab_script_dump.py` | REWRITE | 0 / 29 | fixture | Lab PDF dump self-check: intent, parse→filename, hybrid write, reply has paths only. | 이번 실행 FAIL / pytest 0 collected; 금지 계약 유지 |
| `iris/ui/_check_learning_button.py` | KEEP | 0 / 8 | Qt | 학습 버튼 스모크 — test_mode MainWindow + 상태 토글 (표시 확인용). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_lifecycle_close_exit.py` | KEEP | 0 / 0 | mock,Qt | Deterministic closeEvent exit smoke — no live model. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_live_activity_reasoning.py` | INVESTIGATE | 0 / 47 | mock,Qt | Live Activity reasoning button and tool-use line. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/ui/_check_local_vibe_smoke.py` | KEEP | 0 / 0 | - | Product Control smoke for a running IRIS desktop and a disposable workspace. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_material_excerpt.py` | KEEP | 0 / 19 | fixture | 채팅 자료 발췌 self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_mcp_tool_error.py` | KEEP | 0 / 14 | mock,fixture | 도구 실행 오류는 Hermes 연결 실패 횟수에 들어가지 않는다. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_mic_listen_stop.py` | KEEP | 0 / 5 | - | 마이크 끄기 후 늦은 STT 콜백이 듣기 UI를 다시 켜지 않는지 검사. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_model_picker_tiers.py` | KEEP | 0 / 23 | Qt | 모델 콤보 tier 색/플래그 자체 점검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_new_chat_shortcut.py` | KEEP | 0 / 10 | Qt | Ctrl+N / force 새 채팅 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_no_toolcalls_gate.py` | KEEP | 0 / 25 | - | FM-NO-TOOLCALLS 자검 — SelectionGate + TurnNotice. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ollama_quota_refresh.py` | KEEP | 0 / 13 | Qt | Ollama 할당량 즉시 갱신·표시 자검 (단계별). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_ollama_research_citations.py` | KEEP | 0 / 0 | - | Ollama에 자료조사형 질문 10개 → Sources/인용 칩 파이프라인 검증. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_open_folder_flow.py` | KEEP | 0 / 0 | Qt | Reproduce Open Folder → Opening → Theia (run_bat-like). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_open_path_paste.py` | KEEP | 0 / 12 | fixture,Qt | apple.txt 경로 거절과 붙여넣기 분기. 클립보드 원문은 출력하지 않는다. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_optimistic_you.py` | KEEP | 0 / 18 | - | Optimistic You: latch + early present before AttachmentWorker, no double append. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_pdf_export.py` | KEEP | 0 / 34 | fixture,Qt | ponytail: PDF 저장 self-check. 자식 크래시·슬롯 TypeError가 이 프로세스를 죽이면 실패. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_pdf_ocr.py` | KEEP | 0 / 2 | fixture | ponytail: 스캔 PDF OCR 폴백 self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_pdf_page_range.py` | KEEP | 0 / 36 | mock,fixture | PDF page_from/page_to + incomplete manifest self-check. | 이번 실행 PASS; 현재 계약 유지 |
| `iris/ui/_check_project_python.py` | KEEP | 0 / 7 | fixture | 워크스페이스 .venv 바인딩 self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_project_read_file.py` | KEEP | 0 / 20 | mock,fixture | project.read_file — disk UTF-8 dual of write_project_file. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_project_read_list_edit_live.py` | INVESTIGATE | 0 / 0 | - | Live control HTTP: list_files → read_file → ide.edit (Iris must be running). | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/ui/_check_project_run_terminal.py` | KEEP | 0 / 28 | - | project.run / runTerminalCommand 회귀 — dual-bridge skip + poller markers. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_route_cooldown_live.py` | INVESTIGATE | 0 / 11 | - | 429 cooldown wiring contract. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/ui/_check_settings_boot_fix.py` | KEEP | 0 / 7 | Qt | 설정 닫힘 / 기동 hang 계약 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_setup_hermes_live.py` | INVESTIGATE | 0 / 0 | - | Live check: hermes install → gateway → core smoke. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/ui/_check_setup_protocol.py` | INVESTIGATE | 0 / 29 | - | 시작 프로토콜 모듈 자검 — UI 없이 상태/상수만. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/ui/_check_sidecar_done_landing.py` | KEEP | 0 / 13 | mock,fixture,Qt | Sidecar Turn ended → host done → worker finished_ok → DB assistant. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_stream_token_usage.py` | KEEP | 0 / 13 | mock | Stream token usage wiring contract. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_summary_display.py` | KEEP | 0 / 51 | Qt | 연번 10 — Iris 답변 화면은 요약만. 원문·사용자 메시지·풀 렌더는 유지. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_terminal_force.py` | KEEP | 0 / 13 | - | Companion 실행은 IDE 터미널(project.run)만. Hermes terminal / browser-만으로는 성공 아님. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_terminal_output_mirror.py` | KEEP | 0 / 24 | - | U08 — Runtime stdout/stderr → Theia appendTerminalOutput mirror contract. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_turn_finish_orphan.py` | KEEP | 0 / 7 | Qt | 같은 대화 promote 직후 owning=None finished_ok가 DB에 남는지. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_turn_followup.py` | KEEP | 0 / 28 | Qt | 같은 대화의 중지·오류·늦은 신호·재시작 복원·종료 시 워커 취소. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_vibe_reveal.py` | KEEP | 0 / 6 | fixture | Vibe reveal/run 자가점검 (디스크·헬퍼; IDE GUI 타이핑/터미널은 수동). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_web_run_actions.py` | KEEP | 0 / 9 | mock | Control web.run_* registered; missing key → structured error (no hang). | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_wiki.py` | KEEP | 0 / 61 | fixture,Qt | ponytail: Iris Wiki write / slug / inbox self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_wiki_save_intent.py` | KEEP | 0 / 9 | fixture | ponytail: wiki save intent parsing self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_wiki_study_ux.py` | KEEP | 0 / 24 | fixture,Qt | 위키 공부 UX 자검 — 메모 / 선택 FAB / 인용 칩. | 현 계약 보존; 실행 미확인 |
| `iris/ui/_check_workspace_chat_host.py` | KEEP | 0 / 16 | Qt | 메일/캘린더/위키 오른쪽 칸이 IDE IdeUnifiedShell 8:2 + 채팅 호스트를 쓰는지 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/ai_hub/_check_ollama_panel.py` | KEEP | 0 / 52 | Qt | Self-check: AI Hub Ollama panel wires catalog + pull + CLI paste + library link. | 현 계약 보존; 실행 미확인 |
| `iris/ui/browser/_check_mini_player.py` | KEEP | 0 / 41 | Qt | _check_youtube_helper, _check_registry | 현 계약 보존; 실행 미확인 |
| `iris/ui/browser/_check_webengine_setup.py` | INVESTIGATE | 0 / 5 | - | Self-check: Chrome-like UA strips QtWebEngine. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `iris/ui/chat/_check_app_demo_ping.py` | KEEP | 0 / 24 | mock | Phase 3: app.demo_ping SpeakTools + App Host meta. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_app_directory_ui.py` | KEEP | 0 / 19 | fixture,Qt | Phase 4c: searchable App Directory UI. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_app_host.py` | KEEP | 0 / 23 | Qt | App Host Phase 1: fixture load + ping/pong handshake. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_app_mention_ui.py` | KEEP | 0 / 9 | fixture,Qt | Unit 3: composer @app mention completer + send opens directory app. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_app_offer_reopen.py` | KEEP | 0 / 20 | fixture,Qt | P2: ChatAppOffer present + 다시 보기 reopen link. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_app_offer_stack.py` | KEEP | 0 / 18 | fixture,Qt | P4: multi-offer stack on ChatPanel (cap, list, active id). | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_app_open.py` | KEEP | 0 / 20 | mock | P3: app.open SpeakTools + directory demo-ping. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_app_present_html.py` | KEEP | 0 / 20 | mock | P1: app.present_html SpeakTools + ephemeral App Host materialization. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_card_html.py` | KEEP | 0 / 29 | Qt | Card HTML painters. Models in, table and pre markup out. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_card_models.py` | KEEP | 0 / 17 | - | Card view models. Fence parse and display fields. No HTML. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_chat_blocks.py` | KEEP | 0 / 38 | fixture,Qt | chat_blocks / chat_renderer 통합 자검 — Cursor식 블록 HTML + 화면별 스모크. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_chat_full_view.py` | KEEP | 0 / 0 | - | 답변 전체보기 overlay는 제거됨 — 채팅 높이 조절 자검으로 위임. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_chat_readability.py` | KEEP | 0 / 11 | Qt | Render real Qt widgets for chat typography, code, tables and streaming QA. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_chat_resize.py` | KEEP | 0 / 32 | Qt | 채팅 영역 높이 드래그 자검 — overlay 없이 패널 자체가 커진다 (H1 primary). | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_chat_zoom_restore.py` | KEEP | 0 / 8 | Qt | H1 chat zoomFactor must return to 1.0 after browser-workspace leave. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_composer_drop.py` | KEEP | 0 / 58 | Qt | Composer 드롭 @경로 변환 · 칩 self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_frc06_panel_land.py` | KEEP | 0 / 14 | Qt | FRC-06: ChatPanel public land/stream APIs paint H1 DOM, not ghost '_log'. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_gpt_answer_contract.py` | KEEP | 0 / 28 | fixture,Qt | P3 실전 답변 계약 자검 — binary fence→matrix, plot merge, extract 신뢰도. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_h1_typing_drip.py` | KEEP | 0 / 15 | Qt | H1 plain typing drip: PartStream text grows gradually via _type_next_chunk. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_h1_wheel_hit.py` | KEEP | 0 / 8 | Qt | H1TranscriptHost must scroll DOM when QWheelEvent lands on the host wrapper. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_model_picker_open.py` | KEEP | 0 / 8 | Qt | Model picker open path must pass favorites and keep frameless-safe parent. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_model_picker_roster.py` | KEEP | 0 / 27 | - | Picker colors/blurbs/sort follow roster meta (not tool_support primary). | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_run_approval.py` | KEEP | 0 / 56 | fixture,Qt | Shell approval choice. Record the click. Do not run the command. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_scrollbar_transparent.py` | KEEP | 0 / 6 | Qt | Chat transcript scrollbar chrome stays fully transparent. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_shell_controller.py` | KEEP | 0 / 31 | - | U07 / HF-06 shell controller identity map + live paint + cancel. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_shell_gate.py` | KEEP | 0 / 121 | fixture,Qt | Shell wait, auto-run, and Apply write. No user approval file. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_stream_end_idle.py` | KEEP | 0 / 15 | Qt | Plain stream end keeps typing drip until caught up; then idle + H1 land. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_absorb.py` | KEEP | 0 / 16 | fixture,Qt | T9: matrix / diagram absorb into H1 typed parts; primary surface is H1. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_app.py` | KEEP | 0 / 9 | Qt | T5: H1 AppPart inline — complete-HTML gate + calculator iframe in turn. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_code.py` | KEEP | 0 / 12 | Qt | T3: H1 CodePart card — Code/Preview tabs, HTML preview, Copy control. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_h1.py` | KEEP | 0 / 30 | Qt | T2: H1 WebEngine transcript host renders rich MD (not QTextEdit flat dump). | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_no_blank_flash.py` | KEEP | 0 / 7 | Qt | H1 must not blank the page on every land — setHtml only for first paint. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_notices.py` | KEEP | 0 / 32 | fixture,Qt | H1 lands system notices (update / error / note / STT); ghost '_log' stays empty. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_run.py` | KEEP | 0 / 21 | Qt | T7: Code Run → ExecutionPart + ImagePart land on the H1 transcript. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_scroll.py` | KEEP | 0 / 35 | Qt | H1 DOM follow-tail / hold (not hidden '_log' QScrollBar). | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_stream.py` | KEEP | 0 / 10 | Qt | T6: H1 part stream — incomplete fence locks into one code card (no turn thrash). | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_transcript_writing.py` | KEEP | 0 / 21 | fixture,Qt | T4: H1 WritingPart card — edit + Save → Python drain → DB parts update. | 현 계약 보존; 실행 미확인 |
| `iris/ui/chat/_check_typography_import_safe.py` | KEEP | 0 / 5 | Qt | Theme token access must not touch QFontDatabase before QApplication. | 현 계약 보존; 실행 미확인 |
| `iris/ui/ide/_check_ide_hero.py` | KEEP | 0 / 35 | Qt | IDE hero overlay + welcome + intro self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/ide/_check_ide_welcome.py` | KEEP | 0 / 4 | Qt | IDE welcome layer self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/monitor/_check_chat_activity.py` | KEEP | 0 / 26 | Qt | ChatActivityMap 전이 + 행 set_activity 타이머 자검. | 현 계약 보존; 실행 미확인 |
| `iris/ui/settings/_check_voice_runtime_status.py` | KEEP | 0 / 10 | - | Voice runtime 상태 표시 문자열·점 종류 계약. | 현 계약 보존; 실행 미확인 |
| `iris/ui/window/_check_boot_sidebar_sizes.py` | KEEP | 0 / 6 | Qt | Boot intro must not leave left/right sidebars at maxWidth=0. | 현 계약 보존; 실행 미확인 |
| `iris/ui/window/_check_chat_title_fallback.py` | KEEP | 0 / 5 | fixture | LLM 제목 실패 시 휴리스틱만 저장하고, 활동줄 실패 문구를 쓰지 않는다. | 현 계약 보존; 실행 미확인 |
| `iris/ui/window/_check_chat_title_route.py` | KEEP | 0 / 7 | mock | 채팅 제목 라우트: Hermes 켜져 있어도 hermes가 아니다. api: 만 provider API. | 현 계약 보존; 실행 미확인 |
| `iris/ui/window/_check_file_drop.py` | KEEP | 0 / 137 | mock,Qt | File drop + IDE File-menu wiring self-check. | 현 계약 보존; 실행 미확인 |
| `iris/ui/window/_check_hero_companion_sidebar_restore.py` | KEEP | 0 / 4 | Qt | Hero→companion exit must restore left_sidebar visibility. | 현 계약 보존; 실행 미확인 |
| `iris/ui/window/_check_ide_snap_redirect.py` | KEEP | 0 / 34 | Qt | IDE 포커스의 Win+방향키가 아이리스 배치로 가는지. | 현 계약 보존; 실행 미확인 |
| `iris/ui/window/_check_snap_layout.py` | KEEP | 0 / 11 | Qt | 윈도우 11 스냅 레이아웃 — □ 히트테스트와 프레임 두께 0. | 현 계약 보존; 실행 미확인 |
| `iris/ui/window/_check_startup_intro_flash.py` | KEEP | 0 / 6 | Qt | Prove startup flash is gone: first show paints chrome already at opacity 0. | 현 계약 보존; 실행 미확인 |
| `iris/ui/workers/_check_hermes_health_ctor.py` | KEEP | 0 / 6 | - | Ctor contracts for Iris Agent workers. Stale kwargs abort Qt slots. | 현 계약 보존; 실행 미확인 |
| `iris/ui/workspaces/_check_browser_workspace.py` | KEEP | 0 / 28 | Qt | Browser workspace self-check: dedicated shell occupant + companion stay. | 현 계약 보존; 실행 미확인 |
| `iris/ui/workspaces/_check_email_compose.py` | KEEP | 0 / 34 | mock,Qt | 메일 작성 대화상자 — draft 프리필 · Send 버튼 · parent=None · send 분리. | 현 계약 보존; 실행 미확인 |
| `scripts/_check_foundation_native.py` | KEEP | 0 / 10 | mock | Live, temporary Speak capability exercising the product Native dispatcher. | 현 계약 보존; 실행 미확인 |
| `scripts/_check_iris_shortcuts.ps1` | KEEP | 0 / 0 | - | _check_iris_shortcuts | 현 계약 보존; 실행 미확인 |
| `scripts/_check_setup_python_discover.ps1` | INVESTIGATE | 0 / 0 | - | _check_setup_python_discover | 환경/범위/외부 효과 확인 후 gate 편입 |
| `scripts/_check_setup_venv_retire.ps1` | INVESTIGATE | 0 / 0 | - | _check_setup_venv_retire | 환경/범위/외부 효과 확인 후 gate 편입 |
| `scripts/check_attachment_extended_live.py` | INVESTIGATE | 0 / 2 | Qt | Real Hermes responses through production dispatch, including mixed inputs. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `scripts/check_attachment_live.py` | INVESTIGATE | 0 / 3 | mock,Qt | Real fixture files -> Qt composer -> MainWindow dispatch -> live Hermes responses. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `scripts/check_chat_captured_responses.py` | KEEP | 0 / 4 | Qt | Inspect real model responses captured by check_chat_live_rendering.py. | 현 계약 보존; 실행 미확인 |
| `scripts/check_chat_live_rendering.py` | INVESTIGATE | 0 / 0 | Qt | Real MainWindow -> configured worker -> model -> Qt rendering QA. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `scripts/check_ide_external_drop.py` | KEEP | 0 / 7 | Qt | Live Windows OLE drop check on the actual Theia Explorer and editor tabs. | 현 계약 보존; 실행 미확인 |
| `scripts/check_ide_folder_open.py` | KEEP | 0 / 10 | mock,fixture,Qt | Exercise actual folder creation, hooks, Theia startup and page load on Windows. | 현 계약 보존; 실행 미확인 |
| `scripts/check_model_selection_restart.py` | KEEP | 0 / 0 | fixture,Qt | Launch MainWindow in independent processes against isolated local preferences. | 현 계약 보존; 실행 미확인 |
| `scripts/iris_hermes_bench/_check_product_effect.py` | KEEP | 0 / 5 | - | Self-check for product_effect grading (no LLM). | 현 계약 보존; 실행 미확인 |
| `tests/browser/__init__.py` | KEEP | 0 / 0 | - | __init__ | 현 계약 보존; 실행 미확인 |
| `tests/browser/test_browser_agent.py` | KEEP | 9 / 2 | - | Contract tests for the Hermes-driven QWebEngine agent. | 현 계약 보존; 실행 미확인 |
| `tests/browser/test_browser_intent.py` | KEEP | 24 / 1 | - | test_intercept_is_gone, test_gate_stays_a_bool | 이번 실행 PASS; 현재 계약 유지 |
| `tests/browser/test_browser_registry_sync.py` | KEEP | 3 / 1 | - | test_control_names_unique, test_browser_py_has_no_playwright | 이번 실행 PASS; 현재 계약 유지 |
| `tests/browser/test_browser_session_unit.py` | KEEP | 45 / 7 | mock | test_reject_javascript_url, test_normalize_bare_host | 현 계약 보존; 실행 미확인 |
| `tests/conftest.py` | KEEP | 0 / 0 | Qt | Qt test-session bootstrap; must run before any test creates QApplication. | 현 계약 보존; 실행 미확인 |
| `tests/iris_engine_fake_agent.py` | KEEP | 0 / 1 | - | In-process stand-in for Hermes AIAgent. Used only by sidecar spawn tests. | 현 계약 보존; 실행 미확인 |
| `tests/iris_engine_hang_after_turn_ended_agent.py` | KEEP | 0 / 0 | - | Fake AIAgent: logs Turn ended then hangs before returning. | 현 계약 보존; 실행 미확인 |
| `tests/iris_mcp_app_resource_server.py` | KEEP | 0 / 0 | - | Tiny stdio MCP resources/read fixture for Phase 4d checks. | 현 계약 보존; 실행 미확인 |
| `tests/test_aec.py` | KEEP | 5 / 0 | - | NLMS AEC + playback tap. | 현 계약 보존; 실행 미확인 |
| `tests/test_api_provider_secrets.py` | KEEP | 2 / 0 | mock,fixture | test_save_encrypts_and_legacy_plaintext_migrates, test_picker_requires_enabled_url_models_and_healthy_status | 현 계약 보존; 실행 미확인 |
| `tests/test_attachment_pipeline.py` | KEEP | 21 / 0 | mock,fixture,Qt | Actual files through Qt selection/drop, extraction, persistence and HTTP payloads. | 현 계약 보존; 실행 미확인 |
| `tests/test_attachment_store.py` | KEEP | 15 / 0 | mock,fixture | Selective folder retrieval, capability boundaries, and chat isolation. | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_avd_paths.py` | KEEP | 13 / 0 | - | AVD 경로 복구 — 다른 PC에서 clone 해도 에뮬레이터가 뜨게 한다. | 현 계약 보존; 실행 미확인 |
| `tests/test_boot_checks_emulator.py` | INVESTIGATE | 6 / 0 | - | BootChecksWorker — 에뮬 우선 + prepare + 이메일 타임아웃. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_call_voice.py` | KEEP | 39 / 6 | Qt | 전화·알림 음성 — 규칙 인텐트, adb 상태 파싱, 낭독 문안, 사이드바 힌트. | 현 계약 보존; 실행 미확인 |
| `tests/test_chat_conversations.py` | KEEP | 25 / 9 | fixture | 대화 세션 저장소 — 세션 분리·제목·되돌리기. | 현 계약 보존; 실행 미확인 |
| `tests/test_chat_message_parts_persist.py` | KEEP | 4 / 0 | fixture | chat_messages.parts_json persist + legacy hydrate (T1 storage only). | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_chat_model_failover.py` | KEEP | 13 / 0 | mock,Qt | 채팅 워커의 모델 자동 전환 — 실패하면 다음 후보로, 맥락은 그 후보용으로 새로 조립. | 현 계약 보존; 실행 미확인 |
| `tests/test_chat_projects.py` | KEEP | 2 / 0 | fixture | 프로젝트 폴더 — 목록 선택, 위키 이름, 그 아래 채팅. | 현 계약 보존; 실행 미확인 |
| `tests/test_chat_rendering_pipeline.py` | KEEP | 8 / 0 | mock,Qt | test_malformed_model_markdown_becomes_rich_document, test_code_is_preserved_including_indentation_and_entities | 현 계약 보존; 실행 미확인 |
| `tests/test_chat_response_end.py` | KEEP | 4 / 0 | Qt | Regression coverage through actual Qt stream completion and Markdown rendering. | 현 계약 보존; 실행 미확인 |
| `tests/test_chat_scroll.py` | KEEP | 2 / 0 | Qt | Exercise the visible H1 transcript in main and IDE companion layouts. | 현 계약 보존; 실행 미확인 |
| `tests/test_chat_typography.py` | KEEP | 6 / 0 | fixture,Qt | test_controls_persist_and_restore, test_invalid_preferences | 현 계약 보존; 실행 미확인 |
| `tests/test_chat_worktree.py` | KEEP | 2 / 0 | fixture | 같은 저장소의 둘째 대화는 worktree 로 나뉘고, 본 트리는 그대로다. | 현 계약 보존; 실행 미확인 |
| `tests/test_code_index.py` | KEEP | 2 / 0 | - | test_titles_unique_within_each_folder, test_module_path_matches_real_import_form | 현 계약 보존; 실행 미확인 |
| `tests/test_companion_chat_drag.py` | KEEP | 3 / 0 | Qt | Continuous IDE chat expansion, stable orb and the main chat fade contract. | 현 계약 보존; 실행 미확인 |
| `tests/test_context_breakdown.py` | KEEP | 2 / 5 | - | Context hover is a single proportional gauge and chat state stays local. | 현 계약 보존; 실행 미확인 |
| `tests/test_email_hermes_provider_fix.py` | KEEP | 4 / 16 | - | 메일 MCP + Hermes provider 오염 복구 자검. | 현 계약 보존; 실행 미확인 |
| `tests/test_email_idle.py` | KEEP | 3 / 9 | Qt | IMAP IDLE 파싱·seq 범위·UI prepend 단위 테스트. | 현 계약 보존; 실행 미확인 |
| `tests/test_email_list_paging.py` | KEEP | 5 / 20 | - | 메일 목록 페이징·날짜 그룹 단위 테스트. | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_emulator_off_ui.py` | INVESTIGATE | 4 / 0 | - | 에뮬 제어가 Qt 메인 스레드를 막지 않는지 — Windows 응답 없음 회귀 방지. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_execution_capture_v2.py` | INVESTIGATE | 6 / 24 | mock,fixture,untracked | test_direct_http_request_matches_capture_with_original_secrets_untouched, test_actual_request_capture_is_opt_i | 타 작업 신규 자산; 통합 후 검증 |
| `tests/test_execution_history.py` | KEEP | 8 / 41 | mock,fixture | test_opt_in_run_events_persist_in_wiki_and_delete_cleanly, test_sensitive_text_is_withheld_before_storage | 현 계약 보존; 실행 미확인 |
| `tests/test_execution_history_ui_v2.py` | INVESTIGATE | 3 / 8 | mock,fixture,Qt,untracked | test_storage_limit_setting_roundtrip, test_detail_pages_keep_long_payload_out_of_preview | 타 작업 신규 자산; 통합 후 검증 |
| `tests/test_execution_history_v2.py` | INVESTIGATE | 13 / 25 | untracked | Execution History V2 contracts; synthetic data and temporary stores only. | 타 작업 신규 자산; 통합 후 검증 |
| `tests/test_execution_management_v2.py` | INVESTIGATE | 14 / 47 | mock,fixture,skip,untracked | test_capacity_counts_wiki_but_excludes_benchmark, test_delete_active_and_queued_events_never_resurrect | 타 작업 신규 자산; 통합 후 검증 |
| `tests/test_execution_store_v2.py` | INVESTIGATE | 8 / 29 | mock,fixture,untracked | test_artifact_roundtrip_single_source_and_dedup, test_concurrent_sequences_and_terminal_state | 타 작업 신규 자산; 통합 후 검증 |
| `tests/test_fpr13_evidence.py` | KEEP | 3 / 0 | mock,fixture | test_scope_of_existing_checks, test_contracts_only_retains_unverified_product_and_live_rows | 현 계약 보존; 실행 미확인 |
| `tests/test_gateway_execution_history.py` | KEEP | 1 / 8 | mock,fixture | test_gateway_turn_records_actual_engine_event_and_terminal | 현 계약 보존; 실행 미확인 |
| `tests/test_gui_singleton_recovery.py` | KEEP | 5 / 0 | mock,fixture | A second launch restores the owned GUI without bypassing the singleton. | 현 계약 보존; 실행 미확인 |
| `tests/test_handoff_summary_worker.py` | KEEP | 8 / 0 | mock,Qt | 인수인계 요약 워커 — 세 백엔드 모두에서 구 모델을 불러 텍스트만 걷어온다. | 현 계약 보존; 실행 미확인 |
| `tests/test_hermes_auth.py` | KEEP | 30 / 0 | mock,fixture | Hermes 401 회귀 — Connected(/health)와 채팅 인증을 섞지 않는다. | 현 계약 보존; 실행 미확인 |
| `tests/test_hermes_gateway_diagnostics.py` | KEEP | 19 / 6 | mock,fixture | Hermes gateway 설치 진단 — 타 PC 실패 모드(G1~G10) 재현 검증. | 현 계약 보존; 실행 미확인 |
| `tests/test_hermes_install_bypass.py` | INVESTIGATE | 22 / 1 | mock,fixture | Hermes uv mount failure detection / wipe helpers / pip 꼬리 메시지. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_hermes_iris_control_sync.py` | KEEP | 3 / 13 | mock,fixture | sync_iris_control home= writes the given tree, not the user Hermes tree. | 현 계약 보존; 실행 미확인 |
| `tests/test_hermes_model_failover.py` | KEEP | 10 / 0 | mock,Qt | Hermes sidecar 경로의 모델 자동 전환. | 현 계약 보존; 실행 미확인 |
| `tests/test_hermes_ollama_options_guard.py` | KEEP | 9 / 0 | mock,fixture | Ollama options 가드 · URL 판별 · config ollama_num_ctx 동기화. | 현 계약 보존; 실행 미확인 |
| `tests/test_hermes_tool_choice.py` | KEEP | 2 / 0 | mock,fixture | test_default_is_auto_and_choices_round_trip, test_invalid_choice_is_rejected_without_writing | 현 계약 보존; 실행 미확인 |
| `tests/test_hermes_workers_engine.py` | KEEP | 13 / 0 | mock,Qt | Default chat path uses shared_engine, not :8642. | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_history_embed_cancel.py` | KEEP | 1 / 2 | mock,fixture | test_cancel_stops_pending_note_embedding_between_requests | 현 계약 보존; 실행 미확인 |
| `tests/test_history_embed_worker.py` | KEEP | 6 / 0 | mock,fixture,Qt | History 백그라운드 색인 워커 — Ollama가 없어도 안전하게 넘어가야 한다. | 현 계약 보존; 실행 미확인 |
| `tests/test_history_failover_settings.py` | KEEP | 8 / 0 | fixture,Qt | History 설정과 AI Hub 모델 전환 설정의 저장·복원 계약. | 현 계약 보존; 실행 미확인 |
| `tests/test_icon_button_padding.py` | KEEP | 3 / 0 | Qt | 아이콘 버튼 회귀 방지 — setFixedSize 에는 padding: 0 이 반드시 따라와야 한다. | 현 계약 보존; 실행 미확인 |
| `tests/test_ide_chat_attachments.py` | KEEP | 1 / 0 | fixture,Qt | Explorer paths must become chat chips with their original names intact. | 현 계약 보존; 실행 미확인 |
| `tests/test_ide_explorer_drop.py` | KEEP | 3 / 0 | mock,Qt | IDE native file drops survive repeated WebEngine target refreshes. | 현 계약 보존; 실행 미확인 |
| `tests/test_ide_frontend_sync.py` | KEEP | 1 / 0 | mock,fixture | Restart must serve the frontend that was built in the workspace. | 현 계약 보존; 실행 미확인 |
| `tests/test_ide_run_no_hang.py` | KEEP | 8 / 0 | fixture,Qt | IDE "실행해줘" 무한 로딩 회귀 방지. | 현 계약 보존; 실행 미확인 |
| `tests/test_ide_terminal_newlines.py` | KEEP | 2 / 14 | fixture | IDE mirror newline regression; Runtime log text stays untouched. | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_agent_background_route.py` | KEEP | 1 / 0 | mock | test_agent_background_route_only_contacts_the_resolved_provider | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_agent_env_example.py` | KEEP | 1 / 0 | - | The distributed environment template matches Iris Agent settings. | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_agent_install_rollback.py` | INVESTIGATE | 4 / 0 | mock,fixture | Staging failures and rollback preserve a selectable engine. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_iris_agent_login_warm_restore.py` | KEEP | 2 / 0 | mock | Windows logon warm task uses Iris Agent and retires the old task. | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_engine_agent_loop.py` | KEEP | 5 / 9 | fixture | test_stop_interrupts_an_active_turn_and_exits_normally, test_system_user_turn_streams_then_stays_alive_for_a_s | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_engine_approval.py` | KEEP | 6 / 0 | mock | test_live_registry_marks_dangerous_actions_confirm_required, test_stripped_confirm_fails_the_boot_assert | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_engine_install.py` | INVESTIGATE | 16 / 8 | mock,fixture | test_engine_hermes_sha_is_the_how_pin, test_home_helpers_stay_private | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_iris_engine_runtime.py` | KEEP | 15 / 3 | mock,fixture | test_shared_engine_is_public_and_reset_is_not, test_shared_engine_returns_the_same_object | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_engine_sidecar.py` | KEEP | 16 / 5 | - | test_unknown_name_is_protocol_and_does_not_raise, test_missing_name_or_non_dict_is_protocol | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_engine_spawn.py` | KEEP | 5 / 4 | mock,fixture | test_hello_child_is_ready_and_second_ensure_does_not_respawn, test_shutdown_kills_the_child | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_engine_turn_pipe.py` | KEEP | 6 / 10 | mock,fixture | test_native_tool_request_survives_unavailable_stdout, test_turn_fails_unknown_then_stop_exits_0 | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_iris_engine_types.py` | KEEP | 10 / 0 | - | test_parse_accepts_system_history_and_trailing_user, test_parse_uses_display_content_when_model_content_is_emp | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_iris_ide_new_window.py` | KEEP | 2 / 0 | mock,fixture | IRIS IDE "새 창"(welcome) 상태 회귀 방지. | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_owned_core_release.py` | KEEP | 9 / 0 | mock,fixture | Release contracts for the bundled, IRIS-owned engine. | 현 계약 보존; 실행 미확인 |
| `tests/test_iris_routines.py` | KEEP | 34 / 0 | fixture | 위키 IRIS 칸 — 상태 스냅샷, 예약 루틴 등록·실행·기록. | 현 계약 보존; 실행 미확인 |
| `tests/test_launcher_failure_report.py` | KEEP | 7 / 0 | mock,fixture,Qt | 런처 — pythonw로 띄운 앱이 즉사하면 이유를 보여 줘야 한다. | 현 계약 보존; 실행 미확인 |
| `tests/test_learning_integration.py` | KEEP | 10 / 2 | fixture,Qt | ShowUI-Aloha Human-Taught Computer-Use 통합 테스트. | 현 계약 보존; 실행 미확인 |
| `tests/test_learning_vlm_permission.py` | KEEP | 5 / 0 | fixture | VLM policy / permission / privacy / runtime 단위 테스트. | 현 계약 보존; 실행 미확인 |
| `tests/test_local_file_access.py` | KEEP | 1 / 0 | fixture | test_default_denies_external_and_system_reads_explicit_root | 현 계약 보존; 실행 미확인 |
| `tests/test_local_skill.py` | KEEP | 27 / 0 | fixture | 업무 학습(로컬) — 녹화 이벤트 정리, 입력 글자 복원, 실행 보조 함수. | 현 계약 보존; 실행 미확인 |
| `tests/test_main_window_context_handoff.py` | KEEP | 33 / 0 | mock,fixture,Qt | MainWindow 배선 — History 기록, 모델 전환 시 맥락 이관, 자동 전환 체인 구성. | 현 계약 보존; 실행 미확인 |
| `tests/test_message_parts.py` | KEEP | 11 / 1 | - | MessagePart domain: parse/serialize round-trip and display MD summary. | 현 계약 보존; 실행 미확인 |
| `tests/test_mic_bootstrap_nonblocking.py` | KEEP | 4 / 0 | Qt | test_click_returns_while_runtime_starts_then_opens_mic, test_second_click_cancels_pending_mic_start | 현 계약 보존; 실행 미확인 |
| `tests/test_mic_waveform_bar.py` | KEEP | 5 / 0 | - | ECG-style mic bar wave helpers. | 현 계약 보존; 실행 미확인 |
| `tests/test_microphone_controller.py` | INVESTIGATE | 12 / 0 | Qt | MicrophoneController 상태/장치/TTS suppress — QAudioSource 없이 Fake capture. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_model_context_handoff.py` | KEEP | 33 / 3 | fixture | 모델을 바꿔도 대화 맥락이 이어지는지 — 아카이브·인수인계·자동 전환. | 현 계약 보존; 실행 미확인 |
| `tests/test_model_favorites_restore.py` | KEEP | 4 / 0 | fixture,Qt | Model picker favorites survive reload and stay visible in brand dialogs. | 현 계약 보존; 실행 미확인 |
| `tests/test_model_selection_persistence.py` | KEEP | 3 / 0 | fixture,Qt | Regression checks for explicit model choice across refresh and process restart. | 현 계약 보존; 실행 미확인 |
| `tests/test_monitor_targets.py` | KEEP | 19 / 1 | - | 모니터링 상태 영속화 — targets 테이블과 PinStore·패널 연동. | 현 계약 보존; 실행 미확인 |
| `tests/test_no_console_window.py` | KEEP | 17 / 0 | - | Regression: Windows subprocess must hide console windows. | 현 계약 보존; 실행 미확인 |
| `tests/test_ollama_cleanup_shutdown.py` | KEEP | 2 / 0 | mock | test_finished_worker_has_no_live_probe_threads, test_interruption_exits_while_provider_probe_is_in_flight | 현 계약 보존; 실행 미확인 |
| `tests/test_ollama_model_cleanup.py` | KEEP | 6 / 0 | fixture | Ollama 모델 정리 — API 모델 정리와 같은 제외 규칙. | 현 계약 보존; 실행 미확인 |
| `tests/test_ollama_stream_limits.py` | KEEP | 1 / 0 | mock | test_chat_uses_model_context_with_cap_and_unlimited_prediction | 현 계약 보존; 실행 미확인 |
| `tests/test_openai_compat_headers.py` | KEEP | 2 / 0 | mock | test_json_and_stream_requests_set_iris_user_agent, test_cloudflare_1010_does_not_retry_x_api_key | 현 계약 보존; 실행 미확인 |
| `tests/test_orb_finish_idle_sync.py` | KEEP | 1 / 1 | Qt | test_finish_current_turn_leaves_idle_after_deferred_dispatcher_clear | 현 계약 보존; 실행 미확인 |
| `tests/test_part_contract.py` | KEEP | 10 / 4 | - | T8: model / SpeakTools part contract — templates gated; free HTML is text. | 현 계약 보존; 실행 미확인 |
| `tests/test_part_stream.py` | KEEP | 3 / 6 | - | PartStreamBuffer: str chunks → open/delta/close; incomplete fence → code. | 현 계약 보존; 실행 미확인 |
| `tests/test_past_chats.py` | KEEP | 42 / 2 | mock,fixture,Qt | 이전 대화 참고 — 검색 범위, 채팅 삭제 시 망각, MainWindow 배선. | 현 계약 보존; 실행 미확인 |
| `tests/test_pcm_convert.py` | KEEP | 1 / 0 | - | 48k stereo float → 16k mono int16. | 현 계약 보존; 실행 미확인 |
| `tests/test_pin_store.py` | KEEP | 16 / 1 | - | 고정(pin) 대상 관리 — 최대 3개 제한과 영속화. | 현 계약 보존; 실행 미확인 |
| `tests/test_pinned_monitor.py` | KEEP | 19 / 0 | Qt | 고정 창 감시 — 창 찾기, 화면 모델 선택, 알림 발생. | 현 계약 보존; 실행 미확인 |
| `tests/test_pitch_shift.py` | KEEP | 18 / 0 | - | 재생 단계 피치 시프트 — 길이는 유지하고 음높이만 올린다. | 현 계약 보존; 실행 미확인 |
| `tests/test_quota_gauge_fill.py` | KEEP | 4 / 0 | Qt | 할당량 게이지 비율·색상 자검. | 현 계약 보존; 실행 미확인 |
| `tests/test_recorder_gate_flow.py` | KEEP | 2 / 0 | - | Recorder poll 분기 — end/drop이 preroll return에 삼켜지지 않는지. | 현 계약 보존; 실행 미확인 |
| `tests/test_request_model.py` | KEEP | 7 / 0 | mock,Qt | 채팅 요청은 슬롯 모델을 유지하고, provider가 있으면 광고 이름으로 바꾸지 않는다. | 현 계약 보존; 실행 미확인 |
| `tests/test_review_fixes.py` | KEEP | 10 / 0 | Qt | 코드 리뷰에서 나온 버그 — 비밀번호 키 유출, Shift 빠짐, 재생 실패, 채팅 가로채기 등. | 현 계약 보존; 실행 미확인 |
| `tests/test_routine_cli_headless.py` | KEEP | 13 / 0 | mock,fixture | 헤드리스 실행기 — 아이리스가 꺼져 있을 때 예약 루틴이 실제로 도는 경로. | 현 계약 보존; 실행 미확인 |
| `tests/test_routine_execution_history.py` | KEEP | 1 / 3 | mock | test_routine_worker_reports_actual_prepared_request_and_response | 현 계약 보존; 실행 미확인 |
| `tests/test_routine_search.py` | KEEP | 21 / 0 | mock,fixture | 루틴 웹 검색 — 실제 자료를 모델에 쥐여주는 단계. | 현 계약 보존; 실행 미확인 |
| `tests/test_routine_wake_and_ui.py` | KEEP | 25 / 0 | mock,fixture,Qt | 꺼져 있어도 실행 · 루틴별 모델 · 목록 화면. | 현 계약 보존; 실행 미확인 |
| `tests/test_screen_capture_png.py` | KEEP | 5 / 4 | - | 캡처 → PNG 변환, 특히 비전 모델 전송용 축소. | 현 계약 보존; 실행 미확인 |
| `tests/test_settings_dialog_perf.py` | KEEP | 3 / 0 | mock | 설정창 열기 경로 — UI 스레드 블로킹 제거 회귀. | 현 계약 보존; 실행 미확인 |
| `tests/test_settings_mic_monitor.py` | KEEP | 1 / 0 | - | Settings 다이얼로그가 자체 AudioRecorder를 만들지 않는지. | 현 계약 보존; 실행 미확인 |
| `tests/test_settings_section_visibility.py` | KEEP | 1 / 0 | Qt | Settings sections must never be shown as temporary top-level windows. | 현 계약 보존; 실행 미확인 |
| `tests/test_settings_service.py` | KEEP | 9 / 0 | fixture | test_custom_ide_without_exe_path_rejected, test_customized_empty_parents_rejected | 현 계약 보존; 실행 미확인 |
| `tests/test_setup_hermes_runtime_repair.py` | INVESTIGATE | 4 / 0 | mock,fixture | 설치 프로토콜 — 깨진 Hermes 런타임 자동 감지·복구. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_setup_protocol_choice.py` | INVESTIGATE | 7 / 0 | mock | 시작 프로토콜 — needs_user choice 상태머신 + fake runner 시퀀스. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_setup_protocol_inference.py` | INVESTIGATE | 13 / 0 | mock | 시작 프로토콜 — 클라우드 스텁만으로는 Core가 통과하면 안 된다. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_silero_vad.py` | INVESTIGATE | 6 / 0 | mock,fixture | Silero VAD 설치/다운로드/스코어. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_source_launch.py` | KEEP | 4 / 1 | mock,fixture | 소스 우선 런처 — frozen → .venv hop 로직 자검. | 현 계약 보존; 실행 미확인 |
| `tests/test_speech_gate.py` | KEEP | 7 / 0 | - | SpeechGate 최소 검증. | 현 계약 보존; 실행 미확인 |
| `tests/test_startup_model_status.py` | KEEP | 1 / 0 | Qt | Startup model discovery must preserve selection and never raise in a Qt slot. | 현 계약 보존; 실행 미확인 |
| `tests/test_startup_no_flash.py` | KEEP | 2 / 2 | mock | Startup does not re-arm visible panels or flash the orb. | 현 계약 보존; 실행 미확인 |
| `tests/test_state_detector.py` | KEEP | 10 / 0 | - | 화면 상태 판정 — 모델 응답 파싱과 실패 흡수. | 현 계약 보존; 실행 미확인 |
| `tests/test_stt_queue.py` | KEEP | 1 / 0 | Qt | STT 큐는 capture를 멈추지 않고 순차 처리한다. | 현 계약 보존; 실행 미확인 |
| `tests/test_stt_ux.py` | KEEP | 11 / 2 | fixture,Qt | STT UX: 상태 문구·pending 버블·STATE 라벨. | 현 계약 보존; 실행 미확인 |
| `tests/test_text_normalizer.py` | KEEP | 5 / 0 | - | test_pronunciation_override, test_markdown_and_path_cleanup | 현 계약 보존; 실행 미확인 |
| `tests/test_toast_click.py` | KEEP | 15 / 0 | mock | 토스트 클릭 — URI 스킴 등록과 클릭 처리. | 현 계약 보존; 실행 미확인 |
| `tests/test_tone_router.py` | KEEP | 9 / 10 | - | test_parse_emotion_label, test_expressive_labels_are_detected | 현 계약 보존; 실행 미확인 |
| `tests/test_tts_fast_backend.py` | KEEP | 5 / 0 | mock | test_fast_path_uses_streaming_and_preserves_prepared_prompt, test_fast_stream_rejects_whole_audio_result | 현 계약 보존; 실행 미확인 |
| `tests/test_tts_pipeline.py` | KEEP | 27 / 0 | mock,Qt | test_starts_first_chunk, test_keeps_gpu_busy_when_ready_already_queued | 현 계약 보존; 실행 미확인 |
| `tests/test_tts_profile_routing.py` | KEEP | 10 / 9 | fixture | 프로필 경로 라우팅 계약 — mock 모드라 실제 모델을 부르지 않는다. | 현 계약 보존; 실행 미확인 |
| `tests/test_tts_service_contract.py` | KEEP | 8 / 2 | mock,fixture,skip | qwen-tts 호출 계약 테스트. | 현 계약 보존; 실행 미확인 |
| `tests/test_tts_stream.py` | KEEP | 8 / 0 | mock,fixture | test_waits_for_start_ms, test_opens_early_when_stream_ends | 현 계약 보존; 실행 미확인 |
| `tests/test_unified_approval_contract.py` | KEEP | 7 / 23 | fixture | test_all_confirmed_actions_use_card_and_fail_closed, test_scoped_approval_binds_workspace_action_and_arguments | 현 계약 보존; 실행 미확인 |
| `tests/test_user_turn_dispatcher.py` | KEEP | 8 / 0 | Qt | test_idle_submit_dispatches_immediately, test_busy_submit_waits_until_finish | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_voice_dataset.py` | KEEP | 4 / 0 | fixture | test_recursive_discovery_and_extensions, test_analyze_wav_and_quality | 현 계약 보존; 실행 미확인 |
| `tests/test_voice_effects.py` | KEEP | 3 / 0 | - | test_disabled_is_byte_identical, test_enabled_is_stream_safe_and_bounded | 현 계약 보존; 실행 미확인 |
| `tests/test_voice_integration.py` | KEEP | 17 / 0 | mock,fixture,Qt | test_save_and_load_roundtrip, test_legacy_missing_dir_maps_to_default | 현 계약 보존; 실행 미확인 |
| `tests/test_voice_pitch_default.py` | KEEP | 3 / 0 | - | PR4 기본 피치(+1.5)가 평소 TTS에 남지 않게. | 현 계약 보존; 실행 미확인 |
| `tests/test_voice_profile.py` | INVESTIGATE | 10 / 21 | fixture,skip | test_save_load_roundtrip, test_tone_without_ref_code_does_not_support_icl | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_voice_turn_logic.py` | KEEP | 12 / 0 | Qt | test_voice_turn_does_not_touch_keyboard_draft, test_duplicate_stt_is_ignored | 현 계약 보존; 실행 미확인 |
| `tests/test_wave17_adaptive_context.py` | KEEP | 19 / 0 | mock | WAVE 1.7 FRC-01: adaptive context budget + compact tool surface. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave17_control_surface.py` | KEEP | 1 / 7 | mock,Qt | test_native_registry_survives_disabled_http_or_bind_failure | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_wave17_foundation_provider.py` | KEEP | 1 / 6 | fixture | test_provider_stream_reports_in_band_errors_and_can_be_closed | 현 계약 보존; 실행 미확인 |
| `tests/test_wave17_memory.py` | KEEP | 3 / 0 | fixture | test_native_memory_requires_trusted_local_context_and_human_approval, test_scope_revision_and_delete_survive_r | 현 계약 보존; 실행 미확인 |
| `tests/test_wave17_native_gateway.py` | KEEP | 5 / 65 | mock,fixture,skip | test_gateway_dispatch_grants_only_safe_capabilities, test_gateway_token_scope_ownership_rotation_and_revocatio | 현 계약 보존; 실행 미확인 |
| `tests/test_wave17_native_mcp.py` | KEEP | 8 / 40 | mock,fixture,skip | test_disabled_invalid_and_unregistered_servers_do_not_spawn, test_mcp_ui_uses_shared_catalog_without_exposing_ | 현 계약 보존; 실행 미확인 |
| `tests/test_wave17_skill_tools.py` | KEEP | 2 / 16 | mock,fixture | test_registered_skill_can_be_listed_and_read_without_arbitrary_paths, test_skill_management_shares_profile_and | 현 계약 보존; 실행 미확인 |
| `tests/test_wave17_turn_context.py` | KEEP | 7 / 24 | mock,fixture,Qt | test_qt_dispatch_preserves_host_identity, test_engine_dispatch_uses_frozen_context_and_strips_model_identity | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_clarify_product.py` | KEEP | 7 / 35 | mock,fixture | test_model_cannot_forge_answer_and_gui_ticket_is_one_use, test_cancel_restart_and_expiry_reject_a_pending_answ | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_completion_land.py` | KEEP | 1 / 4 | - | test_unverified_completion_does_not_land_model_success_claim | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_context_effective.py` | KEEP | 6 / 0 | mock,Qt | WAVE 18 HF-03: ContextWindowLayers honesty — usable budget ≠ advertised. | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_wave18_context_gui.py` | KEEP | 6 / 11 | - | GUI prompt budget keeps connected-service turns tool-capable on local models. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_delegate_execution.py` | KEEP | 15 / 49 | mock,fixture | W18-05: delegated work must run under host authority, then settle itself. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_delegate_scope_bridge.py` | KEEP | 1 / 1 | fixture | The host must carry a child grant ceiling into its sidecar turn. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_document_reliability.py` | KEEP | 6 / 24 | mock,fixture,skip | W18-08 PDF extraction contracts independent of GUI and model output. | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_wave18_host_evidence.py` | KEEP | 19 / 52 | mock,fixture | Host completion evidence for explicit tool work on the shared Engine path. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_hotfix2_provider_e2e.py` | KEEP | 5 / 55 | mock,fixture | Script responses only at the OpenAI provider boundary; keep the owned Engine and tool path. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_hotfix3_final_patch_phase01.py` | KEEP | 3 / 4 | mock | test_benchmark_generation_reserve_reduces_input_budget, test_profile_captures_and_verifies_generation_above_ge | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_hotfix3_final_patch_phase02.py` | KEEP | 5 / 10 | fixture | Focused contracts for the Phase 02 call ledger and frozen benchmark settings. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_hotfix3_final_patch_phase03.py` | KEEP | 1 / 4 | - | Phase 03 entry gate: synthetic observation must not become formal scoring. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_hotfix3_phase02.py` | KEEP | 7 / 37 | mock,fixture | Phase 02: active context is separate from immutable chat history. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_hotfix3_phase03.py` | KEEP | 10 / 45 | mock,fixture | Phase 03 contracts: active context controls, request effort, benchmark isolation. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_legacy_dependency.py` | KEEP | 2 / 7 | mock,fixture | W18-06 legacy setup must verify the Owned home it just configured. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_mcp_gateway_extension.py` | KEEP | 7 / 41 | mock,fixture,Qt | W18-07 Gateway/MCP/extension reliability contracts. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_product_lifecycle.py` | KEEP | 17 / 40 | mock,fixture,Qt | W18-08 product cancellation and lifecycle regressions. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_residual_product_paths.py` | KEEP | 8 / 31 | mock,fixture | W18-04 residual Hermes paths must reach product services honestly. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_skill_product.py` | KEEP | 3 / 26 | mock,fixture | test_approved_custom_skill_remains_visible_after_many_bundled_skills, test_named_skill_view_is_not_capped_by_l | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_todo_product.py` | KEEP | 8 / 19 | mock,fixture | Real host-result Todo evidence, persistence, and cancellation contracts. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave18_tool_surface_compact.py` | KEEP | 3 / 4 | - | test_compact_prompt_keeps_explicit_get_state_token_visible, test_compact_surface_has_get_state_ambient_visibil | 이번 실행 PASS; 현재 계약 유지 |
| `tests/test_wave18_voice_synthesis.py` | KEEP | 11 / 30 | mock,fixture | W18-04: Hermes TTS must produce a real, approved local audio artifact. | 현 계약 보존; 실행 미확인 |
| `tests/test_wave19_benchmark_adapters.py` | INVESTIGATE | 8 / 24 | mock,fixture | test_tool_metrics_detect_structured_domain_errors_without_changing_results, test_swe_grader_runs_offline_with_ | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_wave19_benchmark_core.py` | INVESTIGATE | 8 / 21 | fixture | Small contracts for durable, isolated benchmark execution. | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_wave19_benchmark_provider.py` | INVESTIGATE | 6 / 5 | mock,fixture | test_only_local_fixed_model_and_explicit_tools_are_admitted, test_sampling_and_budget_are_shared_and_reasoning | 환경/범위/외부 효과 확인 후 gate 편입 |
| `tests/test_wave19_hotfix_phase01.py` | INVESTIGATE | 7 / 9 | mock,fixture,untracked | test_native_gpt_oss_preserves_observed_128k_and_bounds_generation, test_native_other_model_keeps_existing_cont | 타 작업 신규 자산; 통합 후 검증 |
| `tests/test_wave19_native_driver.py` | KEEP | 7 / 20 | - | test_single_turn_capture_keeps_every_native_submission_without_another_model_call, test_official_tool_result_r | 현 계약 보존; 실행 미확인 |
| `tests/test_wiki_batch_save.py` | KEEP | 5 / 2 | fixture | 여러 PDF 위키 저장. 전부 넣고, 건마다 상태를 알리고, 재첨부는 같은 배치로 남긴다. | 현 계약 보존; 실행 미확인 |
| `tests/test_wiki_history_rag.py` | KEEP | 21 / 7 | fixture | 위키 History 기록과 하이브리드 RAG 검색. | 현 계약 보존; 실행 미확인 |
| `tests/test_wiki_model_routing.py` | KEEP | 3 / 0 | mock | Keep wiki's Hermes route usable when a cloud model needs login. | 현 계약 보존; 실행 미확인 |
| `tests/test_wiki_original_forced.py` | KEEP | 8 / 0 | mock,fixture | PDF/URL wiki saves must leave an on-disk original beside the note. | 현 계약 보존; 실행 미확인 |
| `tests/test_wiki_page_memos.py` | KEEP | 2 / 1 | fixture | 위키 페이지 메모 — vault 밖 저장. | 현 계약 보존; 실행 미확인 |
| `tests/test_wiki_save_flow.py` | KEEP | 6 / 20 | fixture | test_answer_save, test_research_routing | 현 계약 보존; 실행 미확인 |
| `tests/test_wiki_save_notice.py` | KEEP | 2 / 0 | Qt | 위키 저장 안내 — 화면 이동 없이 클릭 경로만 남긴다. | 현 계약 보존; 실행 미확인 |
| `tests/test_wiki_selected_model.py` | KEEP | 5 / 14 | mock | 위키 모델 호출은 채팅에서 고른 제공자로 간다. | 현 계약 보존; 실행 미확인 |
| `tests/test_win32_ide_hooks.py` | KEEP | 3 / 0 | mock,Qt | Windows IDE hooks must import and preserve pointer-sized API values. | 현 계약 보존; 실행 미확인 |
| `tests/test_window_alt_tab_filter.py` | KEEP | 9 / 0 | - | Alt+Tab 노출 판정 회귀 테스트. | 현 계약 보존; 실행 미확인 |
| `tests/test_windows_mic_device.py` | KEEP | 1 / 0 | Qt | Windows에서 실제 입력 장치를 연다. 장치가 없으면 skip. | 현 계약 보존; 실행 미확인 |
| `tests/test_workspace_chat.py` | KEEP | 1 / 0 | fixture,Qt | 메일/캘린더 오른쪽 칸은 IDE와 같은 채팅 호스트를 쓴다. | 현 계약 보존; 실행 미확인 |

### 내장 self-check 후보 — INVESTIGATE

이 목록은 프로그램 내부의 main guard와 assert를 검출한 후보다. 자동으로 `python -m` 실행하면 setup/network/app 동작이 시작될 수 있다. 독립 pytest로 옮길 보장과 실제 CLI를 먼저 구분한다. 각 후보의 신규 보장은 기존 주제를 보존한 격리된 contract로 대응한다.

| 파일 | test 정의 / assert | 주제 | 분류 |
|---|---:|---|---|
| `iris/assets/branding.py` | 0 / 1 | 앱 아이콘·표시 이름 — 창/작업표시줄용. | INVESTIGATE |
| `iris/assets/setup_logos.py` | 0 / 7 | 설치 프로토콜 단계별 브랜드 로고 (Ollama / Iris Agent / IRIS). | INVESTIGATE |
| `iris/assets/windows_taskbar.py` | 0 / 4 | Windows 작업표시줄 아이콘 — AppUserModelID + shortcut 등록/복구. | INVESTIGATE |
| `iris/automation/ide_input.py` | 0 / 1 | IDE 창 포커스·단축키·유니코드 타이핑 (Windows + macOS). | INVESTIGATE |
| `iris/core/activity_privacy.py` | 0 / 9 | UI 표시용 민감정보·이모지 제거 (thinking 한글 허용). | INVESTIGATE |
| `iris/core/chat_block_parser.py` | 0 / 4 | 스트리밍 채팅 본문 — prose / fenced_code / tool 블록 점진 파싱. | INVESTIGATE |
| `iris/core/chat_citations.py` | 0 / 8 | 채팅 답변 속 웹 근거 URL → GPT식 작은 인용 버튼. | INVESTIGATE |
| `iris/core/markdown_text.py` | 0 / 3 | 마크다운 ↔ 채팅 표시·음성용 plain text 변환. | INVESTIGATE |
| `iris/engine/_sidecar_main.py` | 0 / 1 | Hermes-interpreter sidecar entry. | INVESTIGATE |
| `iris/engine/diagram_tool_nudge.py` | 0 / 8 | Soft redirect when the model writes standalone HTML diagrams instead of diagram.render. | INVESTIGATE |
| `iris/engine/tool_error_budget.py` | 0 / 6 | Per-turn tool error limits shared by the Iris sidecar. | INVESTIGATE |
| `iris/infrastructure/agent_runtime.py` | 0 / 9 | Resolve the Iris Agent Home, engine selection, and legacy migration state. | INVESTIGATE |
| `iris/infrastructure/agent_tool_registry.py` | 0 / 33 | Iris Agent native tool registry (Phase 2.5 / §10.1 gate 1). | INVESTIGATE |
| `iris/infrastructure/api_model_meta.py` | 0 / 23 | 커스텀 API 모델 실측 — 사용가능 여부 + 도구지원 3-상태. | INVESTIGATE |
| `iris/infrastructure/api_quota.py` | 0 / 6 | 외부 API 월 할당량(검색·크레딧) 조회. | INVESTIGATE |
| `iris/infrastructure/email_client.py` | 0 / 24 | IMAP/SMTP 이메일 클라이언트 — Gmail·Naver·Daum·Yahoo·iCloud 자동 설정. | INVESTIGATE |
| `iris/infrastructure/external_api_keys.py` | 0 / 15 | 검색·캘린더 외부 API 키 — Iris Agent .env 읽기·저장 + 발급 링크. | INVESTIGATE |
| `iris/infrastructure/iris_agent_client.py` | 0 / 23 | Hermes Agent API Server 클라이언트 — OpenAI 호환 채팅·모델 동기화. | INVESTIGATE |
| `iris/infrastructure/iris_agent_credentials.py` | 0 / 4 | Iris Agent API 키·.env — gateway/client 공용 (순환 import 방지). | INVESTIGATE |
| `iris/infrastructure/iris_agent_errors.py` | 0 / 30 | Iris Agent 채팅 오류 분류 — 게이트웨이 Bearer vs Ollama 클라우드 401. | INVESTIGATE |
| `iris/infrastructure/iris_ide_client.py` | 0 / 1 | IRIS IDE Bridge HTTP client — localhost only. | INVESTIGATE |
| `iris/infrastructure/map_place_search.py` | 0 / 3 | 지도 장소 검색 — Nominatim(무료) + 카카오/네이버/구글맵 열기. | INVESTIGATE |
| `iris/infrastructure/model_descriptions.py` | 0 / 7 | Ollama 모델 짧은 설명(한국어) — 모델 콤보 툴팁·현재 모델 표시·변경 안내용. | INVESTIGATE |
| `iris/infrastructure/ollama_client.py` | 0 / 33 | Ollama HTTP 클라이언트 — 모델 목록·채팅 스트림(thinking 포함). | INVESTIGATE |
| `iris/infrastructure/ollama_usage.py` | 0 / 9 | Ollama Cloud 세션·주간 사용량 조회. | INVESTIGATE |
| `iris/infrastructure/openai_compat_client.py` | 0 / 14 | OpenAI 호환 HTTP 클라이언트 — {base}/models · {base}/chat/completions. | INVESTIGATE |
| `iris/infrastructure/serpapi_client.py` | 0 / 4 | SerpApi HTTP helper for Iris Light docs/self-check. | INVESTIGATE |
| `iris/knowledge/answer_grounding.py` | 0 / 30 | 오늘 사실·위키·구조 질문을 가려 검색과 발췌를 모델 맥락에 넣는다. | INVESTIGATE |
| `iris/knowledge/code_note_prompt.py` | 0 / 9 | 아이리스 구조 노트 발췌. 사용자 위키 테이블(wiki_notes)과 나누어 둔다. | INVESTIGATE |
| `iris/knowledge/history_index.py` | 0 / 35 | Iris Wiki History 검색 — FTS5 키워드 + 임베딩 의미검색 하이브리드. | INVESTIGATE |
| `iris/knowledge/history_store.py` | 0 / 23 | Iris Wiki History — 대화·수행·생성물·입력 데이터의 단일 기록처. | INVESTIGATE |
| `iris/knowledge/iris_state.py` | 0 / 36 | Iris Wiki 'IRIS' 칸 — 아이리스가 지금 어떤 상태인지, 무엇을 하기로 했는지. | INVESTIGATE |
| `iris/knowledge/wiki_claim.py` | 0 / 10 | 위키 작업 목표를 가린다. 답 문장은 모델이 쓴 그대로 둔다. | INVESTIGATE |
| `iris/knowledge/wiki_command.py` | 0 / 19 | 사용자 문장 → 위키 명령. | INVESTIGATE |
| `iris/knowledge/wiki_import_ops.py` | 0 / 7 | 위키 import 공통 로직 (로컬·control surface). | INVESTIGATE |
| `iris/knowledge/wiki_move.py` | 0 / 8 | 이미 있는 사용자 노트를 같은 바이트로 옮긴다. | INVESTIGATE |
| `iris/knowledge/wiki_note_index.py` | 0 / 4 | 저장된 위키 노트 검색. History 대화 색인과 테이블을 나누어 둔다. | INVESTIGATE |
| `iris/knowledge/wiki_ops.py` | 0 / 15 | 위키 명령을 파일에 실행한다. 모델은 요약·문단 번역에만 쓴다. | INVESTIGATE |
| `iris/knowledge/wiki_original.py` | 0 / 18 | 위키 노트 위는 요약, 아래는 원본. PDF는 파일, 웹은 단일 HTML. | INVESTIGATE |
| `iris/learning/elevation.py` | 0 / 10 | 관리자 권한으로 Iris 재실행. | INVESTIGATE |
| `iris/runtime/backend_route.py` | 0 / 28 | 모델 이름 → 어느 백엔드로 어떻게 부를지. | INVESTIGATE |
| `iris/runtime/chat_worktree.py` | 0 / 4 | 같은 git 저장소를 쓰는 다음 대화에만 작업 폴더를 나눈다. | INVESTIGATE |
| `iris/runtime/context_archive.py` | 0 / 20 | 컨텍스트 아카이브 — 모델을 갈아탈 때 남기는 대화 원문 스냅샷. | INVESTIGATE |
| `iris/runtime/context_handoff.py` | 0 / 29 | 모델 인수인계 — 갈아탄 모델에게 이전 맥락을 넘긴다. | INVESTIGATE |
| `iris/runtime/model_failover.py` | 0 / 55 | 모델 자동 전환 — 실패 분류·백오프·전환 체인. | INVESTIGATE |
| `iris/runtime/model_switch.py` | 0 / 28 | 모델 전환 오케스트레이터 — UI가 부르는 단일 진입점. | INVESTIGATE |
| `iris/runtime/routine_runner.py` | 0 / 39 | 루틴을 언제 돌릴지 고르고, 결과를 어떻게 알릴지 다듬는다. | INVESTIGATE |
| `iris/runtime/routine_schedule.py` | 0 / 40 | 루틴 반복 주기 계산 — "매일 9시" 를 다음 실행 시각으로 바꾼다. | INVESTIGATE |
| `iris/runtime/routine_search.py` | 0 / 19 | 루틴 실행 전 웹 검색 — 모델에게 **실제 자료**를 쥐여준다. | INVESTIGATE |
| `iris/runtime/session_write_lock.py` | 0 / 23 | 채팅 슬롯이 같은 대상을 동시에 고치지 않게 하는 표식. | INVESTIGATE |
| `iris/runtime/turn_followthrough.py` | 0 / 28 | 긴 작업 턴 감독. 모델의 완료 문장은 완료 증거가 아니다. | INVESTIGATE |
| `iris/storage/api_providers.py` | 0 / 29 | 커스텀 OpenAI 호환 API 등록 — user_preferences JSON. | INVESTIGATE |
| `iris/storage/chat_title.py` | 0 / 12 | 채팅 목록 제목 — 답변과 같은 모델이 한 줄로 짓는다. | INVESTIGATE |
| `iris/storage/failover_prefs.py` | 0 / 17 | 모델 자동 전환·History 기록 설정 — user_preferences JSON. | INVESTIGATE |
| `iris/storage/ide_recent_folders.py` | 0 / 2 | IDE 최근 열었던 폴더 — ~/.iris-light/ide-recent-folders.json. | INVESTIGATE |
| `iris/storage/iris_agent_login_warm_prefs.py` | 0 / 4 | 로그인 시 Iris Agent gateway 미리 기동 — user_preferences JSON. | INVESTIGATE |
| `iris/storage/model_prefs.py` | 0 / 3 | Ollama 선택 모델·모델 정리 결과 영속화. | INVESTIGATE |
| `iris/storage/routines.py` | 0 / 44 | 사용자가 아이리스에게 시킨 반복 작업 — SQLite 'iris_routines'. | INVESTIGATE |
| `iris/storage/update_notify_prefs.py` | 0 / 7 | 아이리스·아이리스 에이전트 업데이트 알림 허용 — user_preferences JSON. | INVESTIGATE |
| `iris/system/android_emulator.py` | 0 / 27 | Android 에뮬레이터 — 프로젝트 폴더에 AVD·데이터 저장. | INVESTIGATE |
| `iris/system/android_sdk_install.py` | 0 / 4 | Android SDK 패키지 — sdkmanager로 emulator·adb·플랫폼·시스템 이미지를 받는다. | INVESTIGATE |
| `iris/system/app_update.py` | 0 / 4 | GitHub main 대비 앱 소스 업데이트 감지·적용. | INVESTIGATE |
| `iris/system/control_surface.py` | 0 / 20 | Iris Control Surface — 로컬 HTTP 제어면 (Hermes MCP 브리지 대상). | INVESTIGATE |
| `iris/system/desktop_toast.py` | 0 / 16 | 아이리스가 꺼져 있을 때 쓰는 바탕화면 알림. | INVESTIGATE |
| `iris/system/gui_python.py` | 0 / 4 | GUI 기동용 Python — venv Scripts\pythonw 스텁을 건너뛴다. | INVESTIGATE |
| `iris/system/gui_singleton.py` | 0 / 1 | Iris GUI 단일 인스턴스 — control_port 경쟁과 이중 sidecar를 막는다. | INVESTIGATE |
| `iris/system/ide_launcher.py` | 0 / 8 | IDE 경로 해석 · 실행 · 이미 실행 중 탐지 (Windows 우선). | INVESTIGATE |
| `iris/system/ide_tiler.py` | 0 / 10 | IDE / Iris 창을 주 모니터 work area 기준 80:20 타일 배치. | INVESTIGATE |
| `iris/system/iris_agent_control_sync.py` | 0 / 19 | Hermes에 Iris Control 스킬·MCP 자세를 자동 설치·검증. | INVESTIGATE |
| `iris/system/iris_agent_gateway.py` | 0 / 10 | Iris Agent gateway 감지 및 자동 기동. | INVESTIGATE |
| `iris/system/iris_agent_install.py` | 0 / 12 | Install the bundled Iris Agent Core and atomically select a verified slot. | INVESTIGATE |
| `iris/system/iris_agent_login_warm.py` | 0 / 10 | Windows 로그온 시 Iris Agent를 백그라운드로 미리 켠다. | INVESTIGATE |
| `iris/system/iris_agent_memory_nudge.py` | 0 / 1 | Ensure Iris Agent memories/MEMORY.md teaches SpeakTools (one product writer). | INVESTIGATE |
| `iris/system/iris_agent_soul_sync.py` | 0 / 6 | Seed the default Iris identity when the Agent Home has no SOUL.md. | INVESTIGATE |
| `iris/system/iris_ide_runtime.py` | 0 / 1 | IRIS IDE (Eclipse Theia) runtime — install, start, bridge, shutdown. | INVESTIGATE |
| `iris/system/iris_web.py` | 0 / 2 | Iris-owned web search / extract (stdlib urllib). No Hermes checkout web tools. | INVESTIGATE |
| `iris/system/node_runtime.py` | 0 / 1 | Node.js 런타임 탐지·설치 — mobile_mcp / IRIS IDE 공용. | INVESTIGATE |
| `iris/system/ollama_server.py` | 0 / 8 | 로컬 Ollama 서버 감지 및 자동 기동. | INVESTIGATE |
| `iris/system/orb_activity.py` | 0 / 6 | 구체 상태. 프로세스 CPU가 아니라 아이리스가 연 요청이 남았는지로 정한다. | INVESTIGATE |
| `iris/system/project_ops.py` | 0 / 29 | 프로젝트 폴더 찾기·스캐폴드·파일 쓰기 (Iris Control용). | INVESTIGATE |
| `iris/system/routine_wake.py` | 0 / 8 | 아이리스가 꺼져 있어도 루틴이 돌게 하는 Windows 작업 스케줄러 등록. | INVESTIGATE |
| `iris/system/setup_protocol.py` | 0 / 77 | Iris 첫 실행 시작 프로토콜 — Detect / Provision / Wire / Start / Verify. | INVESTIGATE |
| `iris/system/terminal_output_mirror.py` | 0 / 5 | Pure helpers — Execution Runtime stdout/stderr → IDE terminal mirror cursors. | INVESTIGATE |
| `iris/system/uri_handler.py` | 0 / 15 | 'iris-light:' URI 스킴 등록 — 토스트를 눌렀을 때 아이리스가 반응하도록. | INVESTIGATE |
| `iris/ui/chat/at_path_refs.py` | 0 / 4 | 채팅 @경로 참조 — Cursor식 파일/폴더 IDE 이동. | INVESTIGATE |
| `iris/ui/chat/chat_blocks.py` | 0 / 5 | 채팅 출력 블록 — Cursor식 prose / code / tool / citation HTML. | INVESTIGATE |
| `iris/ui/chat/chat_image_view.py` | 0 / 2 | 채팅 인라인 이미지 — 원격 로드 + 클릭 확대(라이트박스). | INVESTIGATE |
| `iris/ui/chat/chat_panel.py` | 0 / 5 | 채팅 패널. | INVESTIGATE |
| `iris/ui/chat/chat_renderer.py` | 0 / 7 | 채팅 단일 렌더 API — prose / code / tool / error / citation. | INVESTIGATE |
| `iris/ui/chat/chat_syntax.py` | 0 / 5 | Pygments 기반 fenced code 문법 강조 — Qt Rich Text용 인라인 style span 생성. | INVESTIGATE |
| `iris/ui/chat/composer_plus_menu.py` | 0 / 8 | Cursor 스타일 Composer + 메뉴 — 첨부·Skill·MCP. | INVESTIGATE |
| `iris/ui/chat/message_regions.py` | 0 / 14 | 채팅 로그에서 답변 영역 찾기 — 본문 클릭으로 전체보기에 들어가기 위한 판정. | INVESTIGATE |
| `iris/ui/chat/model_picker_menu.py` | 0 / 19 | 모델 선택 — Composer + 메뉴와 동일 HUD 팝업 + Ollama/NVIDIA 목록 창. | INVESTIGATE |
| `iris/ui/chat/run_visibility.py` | 0 / 19 | RunVisibility — project.run / shell.run / write_file → chat ToolShellBlock fields. | INVESTIGATE |
| `iris/ui/chat/skill_mcp_dialogs.py` | 0 / 6 | Iris Skills / MCP 관리 창 — 목록·설명·추가·채팅 삽입. | INVESTIGATE |
| `iris/ui/monitor/unified_monitor_panel.py` | 0 / 8 | 실행 화면 + 모니터링 대상 통합 패널 — 우측 영역, 세로 1열. | INVESTIGATE |
| `iris/ui/qt_bootstrap.py` | 0 / 4 | PyQt6 WebEngine startup contract — must run before QApplication. | INVESTIGATE |
| `iris/ui/settings/email_connect_guide.py` | 0 / 9 | 메일 연결 안내 — 제공자별 순서와 설정 페이지. | INVESTIGATE |
| `iris/ui/settings/hud_dialog.py` | 0 / 9 | 설정/프로필 다이얼로그용 Iris HUD 크롬 — 메인 화면 토큰과 맞춤. | INVESTIGATE |
| `iris/ui/shared/cyberspace_theme.py` | 0 / 3 | 사이버스페이스 HUD 테마 — QSS 빌더 및 적용. | INVESTIGATE |
| `iris/ui/widgets/context_ring.py` | 0 / 2 | 채팅 컨텍스트 사용량 추정·원형 게이지. | INVESTIGATE |
| `iris/ui/widgets/hud_quick_launch_icons.py` | 0 / 1 | HUD 퀵런치 아이콘 — QPainter로 브랜드 실루엣 렌더. | INVESTIGATE |
| `iris/ui/widgets/ide_icons.py` | 0 / 1 | IDE 공식 로고 아이콘 — 설치 여부와 무관하게 assets/ide_logos 사용. | INVESTIGATE |
| `iris/ui/wiki_turn.py` | 0 / 8 | 위키 명령 실행. | INVESTIGATE |
| `iris/ui/workers/app_update_worker.py` | 0 / 2 | 앱 업데이트 백그라운드 워커. | INVESTIGATE |
| `iris/ui/workers/backend_call.py` | 0 / 3 | 백엔드 한 번 호출해서 답만 걷어오기 — 워커들이 공유한다. | INVESTIGATE |
| `iris/ui/workers/chat_attempt.py` | 0 / 13 | 채팅 전환 체인의 공용 부품 — Ollama·Hermes 워커가 같이 쓴다. | INVESTIGATE |
| `iris/ui/workers/chat_title_worker.py` | 0 / 2 | 채팅 목록 제목 — 답변에 쓴 모델에게 한 줄만 받는다. | INVESTIGATE |
| `iris/ui/workers/handoff_summary_worker.py` | 0 / 4 | 인수인계문 작성 워커 — 쓰던 모델에게 직접 요약을 시킨다. | INVESTIGATE |
| `iris/ui/workers/iris_agent_update_worker.py` | 0 / 2 | Iris Agent 업데이트 확인·적용 백그라운드 워커. | INVESTIGATE |
| `iris/ui/workers/routine_run_worker.py` | 0 / 4 | 예약 루틴 실행 워커 — 백그라운드로 모델에 물어보고 결과만 돌려준다. | INVESTIGATE |
| `iris/ui/workers/startup_health_worker.py` | 0 / 2 | Startup core health probe — must not block Qt main thread. | INVESTIGATE |
| `iris/ui/workspaces/iris_ide_window.py` | 0 / 7 | IRIS IDE — PyQt6 QWebEngine window for embedded Theia. | INVESTIGATE |
| `scripts/eval_history_search.py` | 0 / 1 | History 검색 평가 — 키워드만으로 충분한가. | INVESTIGATE |
| `scripts/validate_wave17.py` | 0 / 47 | Independent Wave 1.7 evidence. Run from the repository with --help. | INVESTIGATE |

### 별도 fixture 자산 — KEEP

추출/실패/폴더/형식 검사의 입력으로 보존한다. 원본이 유효한 자료인지 여부는 각각의 fixture 계약에 따른다.

- `iris/knowledge/_ffc05_pdf_fixture.py` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/README-QA.md` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/broken.pdf` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder-b/README.md` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder-b/src/main.py` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder/README.md` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder/docs/test.md` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder/fail.py` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder/src/main.py` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder/wait.py` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder/web/index.html` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/iris-test-folder/web/server.py` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/long.txt` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/sentinel.txt` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/test.csv` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/test.json` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/test.log` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/test.md` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/test.txt` — KEEP (fixture; 실행 결과 아님)
- `qa-fixtures/unsupported.bin` — KEEP (fixture; 실행 결과 아님)

### Runner 및 공식 벤치마크 진입점

| 파일 | 분류 | 근거·후속 |
|---|---|---|
| `scripts/run_core_smoke.ps1` | REWRITE | lab 및 문서 계약 실행 누락 해소; GUI/live 분리 |
| `scripts/validate_wave17.py` | INVESTIGATE | 과거 BASELINE/MODEL 및 live 효과; 현 gate로 무조건 실행 금지 |
| `scripts/iris_hermes_bench/prepare.py` | INVESTIGATE | 과거 비교 harness; 공식 결과 보존 |
| `scripts/iris_hermes_bench/run_phase.py` | INVESTIGATE | 과거 Iris/Hermes 비교; 현재 Native와 구분 |
| `scripts/iris_hermes_bench/aggregate.py` | KEEP | 역사 결과 집계; 결과 덮어쓰기 금지 |
| `iris/benchmark/runner.py` | KEEP | 현 공식 suite runner; 이번 전체 실행 금지 |
| `iris/benchmark/official.py` | KEEP | 공식 prepare/score; 이번 결과 변경 금지 |

## 최종 재검증 및 소스 시점

다른 작업의 context/provider 수정이 관찰되어 위 pytest 두 명령을 같은 격리 방식으로 재실행했다. **2026-12-02 15:41:43 KST** 완료: 47 passed + 5 subtests (6.46s), 63 passed (0.73s). 이는 같은 110개의 재실행이며 220개로 합산하지 않는다. 아래 6개 파일은 재실행 전후 SHA가 같았다. 이후 다른 작업의 수정에까지 이 결과를 확장하지 않는다.

| 파일 | 검증 시 SHA-256 |
|---|---|
| `iris/engine/_sidecar_main.py` | `39c6a28ef297d12aac55799f625eb9642283cf8795ca20e9fede59ad0da0a3cc` |
| `iris/infrastructure/ollama_client.py` | `10073a5a776d45bb9bd2c2de51c9cb1532c2a991ee9d66f8413be65d3ebabcd6` |
| `iris/engine/runtime.py` | `708804328464d1f56e5f33e087d60ef9a9733034ebaaf756ab513ddd0d0c252e` |
| `iris/ui/window/main_window.py` | `0f8e6d7add57841e3e261b7741535cf3f7cc5da8dcde733e14c9573d648c0142` |
| `iris/knowledge/content_extract.py` | `9c41079b766b3d1ab55216fd07d5947a5d8def6a231b9fe5fe61a5c6e11f3474` |
| `iris/knowledge/lab_script_dump.py` | `134a6fcbb36c7759aa99fa36d6262d2aab8e9afbd3ecac54c4d2d0aca110207d` |

산출물 검사: 네 보고서 존재, Markdown fence/문서 링크, 원본 페이지 1–71 연속성, inventory 504개 경로의 유일성·실존을 확인했다. `git diff --check`도 exit 0이었다. 이 명령은 untracked 보고서를 검사하지 않으므로 별도 산출물 검사를 생략하지 않았다. 시작 시 dirty 파일 31개 hash 중 2개와 새 benchmark 변경은 타 작업의 동시 변경으로 기록했으며 이 감사에서는 덮어쓰지 않았다.
