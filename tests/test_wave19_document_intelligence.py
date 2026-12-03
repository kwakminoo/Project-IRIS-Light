"""Generic document contracts; no lecture labels or model services required."""
from pathlib import Path
from types import SimpleNamespace
import os
import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('visible_mark', [False, True])
def test_original_document_blank_page_is_not_an_extraction_failure(monkeypatch, visible_mark):
    import json
    from iris.knowledge import content_extract as extract
    report = ROOT / 'docs/code-review/wave19-hotfix/phase-04-final/product-acceptance.json'
    source = next(row for row in json.loads(report.read_text(encoding='utf-8'))['scenarios']
                  if row['id'] == 'computer_vision')
    path = Path(source['source'])
    if not path.is_file():
        pytest.skip('Original acceptance document is not installed')
    import hashlib
    assert hashlib.sha256(path.read_bytes()).hexdigest() == source['sha256']
    if visible_mark:
        import io
        from PIL import Image
        render = extract._page_png
        def marked(page):
            with Image.open(io.BytesIO(render(page))) as image:
                image.putpixel((10, 10), (254, 254, 254))
                output = io.BytesIO()
                image.save(output, format='PNG')
                return output.getvalue()
        monkeypatch.setattr(extract, '_page_png', marked)
        monkeypatch.setattr(extract, '_ocr_for_document', lambda *_: ('', 'OCR_NO_TEXT'))
        with pytest.raises(extract.DocumentExtractionError, match='.') as error:
            extract.read_pdf_pages(path, page_from=45, page_to=45)
        assert error.value.code == 'OCR_NO_TEXT'
        return
    monkeypatch.setattr(extract, '_ocr_for_document', lambda *_: pytest.fail('white page needs no OCR'))
    data = extract.read_pdf_pages(path, page_from=45, page_to=45)
    page = data['page_status'][44]
    assert page['kind'] == 'blank' and page['delivery'] == 'full'
    assert not page.get('error_code') and not page['ocr_attempted']
    assert 'rendered entirely white' in data['text']
    assert data['incomplete']  # Other pages were not read by this range request.


def test_lab_interceptor_and_parser_are_retired():
    source = (ROOT / "iris/ui/window/main_window.py").read_text(encoding="utf-8")
    for name in ("_try_local_lab_dump", "_on_lab_dump_ok", "_on_lab_dump_err", "_lab_dump_worker"):
        assert name not in source
    assert not (ROOT / "iris/knowledge/lab_script_dump.py").exists()
    assert not (ROOT / "iris/ui/workers/lab_dump_worker.py").exists()
    grants = (ROOT / "iris/infrastructure/speak_capability.py").read_text(encoding="utf-8")
    assert '"content.dump_lab_scripts"' not in grants


def test_old_control_action_returns_retired_without_io():
    from iris.system.control_surface import ActionRegistry
    from iris.ui.control_actions.wiki import register_wiki_actions
    registry = ActionRegistry()
    register_wiki_actions(SimpleNamespace(), registry)
    result = registry.invoke("content.dump_lab_scripts", {})
    assert result["ok"] is False
    assert result["result"]["error_code"] == "TOOL_RETIRED"
    assert result["result"]["replacement"] == "content.extract"


def test_system_teaching_uses_generic_document_workflow():
    from iris.system.iris_agent_memory_nudge import _nudge_block
    block = _nudge_block()
    assert "content.dump_lab_scripts" not in block
    assert "document-workflow-v1" in block


def test_old_memory_teaching_is_migrated_without_deleting_user_memory(tmp_path):
    from iris.system.iris_agent_memory_nudge import ensure_memory_nudge
    directory = tmp_path / "memories"
    directory.mkdir()
    memory = directory / "MEMORY.md"
    memory.write_text("User preference: keep my files.\n\n<!-- iris-control-nudge-v44 -->\n"
                      "Use content.dump_lab_scripts.\n", encoding="utf-8")
    ensure_memory_nudge(tmp_path)
    assert "User preference: keep my files." in memory.read_text(encoding="utf-8")
    assert "content.dump_lab_scripts" not in memory.read_text(encoding="utf-8")


def test_folder_cache_distinguishes_same_size_and_mtime_sources(tmp_path):
    from iris.knowledge.content_extract import extract_from_source
    from iris.knowledge.extraction_cache import ExtractionMemo
    first = text_pdf(tmp_path / "first.pdf", 1)
    second = tmp_path / "second.pdf"
    raw = first.read_bytes()
    # PDF content streams are compressed; a different metadata title gives equal-size valid sources.
    import pymupdf
    for path, title in ((first, "FIRST"), (second, "OTHER")):
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            doc.set_metadata({"title": title})
            doc.save(path.with_suffix(".new.pdf"))
        path.write_bytes(path.with_suffix(".new.pdf").read_bytes())
        os.utime(path, ns=(1_700_000_000_000_000_000, 1_700_000_000_000_000_000))
    assert first.stat().st_size == second.stat().st_size
    memo = ExtractionMemo("wave19-cache-identity-" + tmp_path.name)
    a = extract_from_source(str(first), memo=memo, attachment_id="folder")
    b = extract_from_source(str(second), memo=memo, attachment_id="folder")
    assert a["title"] != b["title"]


def text_pdf(path, pages=2):
    import pymupdf
    with pymupdf.open() as doc:
        for i in range(pages):
            page = doc.new_page()
            page.insert_text((40, 40), f"Example {i + 1}", fontsize=22)
            page.insert_text((40, 90), 'sample.ts\nconst value = { answer: 42 };\n    console.log(value);', fontname="cour")
        doc.save(path)
    return path


def test_structure_without_legacy_labels(tmp_path):
    from iris.knowledge.content_extract import read_pdf_pages
    result = read_pdf_pages(text_pdf(tmp_path / "generic.pdf"))
    pages = result["structure"]
    assert pages[0]["page"] == 1
    assert any(b["kind"] == "title_candidate" for b in pages[0]["blocks"])
    assert any(b["kind"] == "code_candidate" for b in pages[0]["blocks"])
    assert pages[0]["file_candidates"][0]["filename"] == "sample.ts"
    assert pages[0]["file_candidates"][0]["language"] == "TypeScript"
    assert pages[1]["related_pages"] == [1]
    assert '    console.log(value);' in result["text"]
    assert result["page_status"][0]["quality"] == "unverified"


def test_delivery_distinguishes_extraction_from_payload(tmp_path):
    from iris.knowledge.content_extract import extract_from_source
    result = extract_from_source(str(text_pdf(tmp_path / "pages.pdf", 3)), char_limit=100)
    assert [r["kind"] for r in result["page_status"]] == ["text"] * 3
    assert result["page_status"][-1]["delivery"] == "none"
    assert result["page_status"][0]["delivery"] in {"full", "partial"}
    assert result["source_available"] is True


def test_pypdf_fallback_has_page_ranges_and_explicit_layout_limit(tmp_path):
    from iris.knowledge.content_extract import _read_pypdf_pages
    result = _read_pypdf_pages(text_pdf(tmp_path / "fallback.pdf", 3), page_from=2, page_to=2,
                              page_limit=None, cancelled=lambda: False)
    assert result["structure_unavailable"] is True
    assert [r["delivery"] for r in result["page_status"]] == ["none", "full", "none"]
    assert [r["kind"] for r in result["page_status"]] == ["unread", "text", "unread"]


def test_attachment_cache_reuse_and_page_delivery(tmp_path, monkeypatch):
    from iris.knowledge import content_extract
    from iris.runtime.attachment_store import AttachmentStore
    store = AttachmentStore()
    path = text_pdf(tmp_path / "pages.pdf", 3)
    store.attach([str(path)])
    aid = next(iter(store.roots))
    original = content_extract.read_pdf_pages
    calls = []
    monkeypatch.setattr(content_extract, "read_pdf_pages", lambda *a, **k: calls.append(1) or original(*a, **k))
    first = store.read_attached_file(aid, path.name, budget=100)
    second = store.read_attached_file(aid, path.name, budget=100)
    assert len(calls) == 1
    assert first.text == second.text
    assert first.page_status[-1]["delivery"] == "none"


def test_prior_pdf_body_becomes_retrievable_reference(tmp_path):
    from iris.runtime.attachment_context import prepare_attachments, inference_messages
    prepared = prepare_attachments([str(text_pdf(tmp_path / "generic.pdf"))])
    history = [{"role": "user", "content": "read", "model_content": prepared.model_content("read")}]
    assert "console.log" in inference_messages(history)[0]["content"]
    history += [{"role": "assistant", "content": "Read preview"}, {"role": "user", "content": "continue"}]
    wire = inference_messages(history)[0]["content"]
    assert "console.log" not in wire
    assert prepared.attachments[0].attachment_id in wire
    assert "content_extract" in wire
    assert "console.log" in history[0]["model_content"]


def test_recoverable_pdf_failure_continues_normal_agent_turn(tmp_path):
    from unittest.mock import Mock
    from iris.runtime.attachment_context import Attachment, PreparedAttachments
    from iris.runtime.user_turn import UserTurn
    from iris.ui.window.main_window import MainWindow
    item = Attachment("a", "", "scan.pdf", "application/pdf", attachment_id="a",
                      error="OCR unavailable", error_code="OCR_ENGINE_MISSING", total_pages=1,
                      page_status=[{"page": 1, "kind": "failed"}], incomplete=True)
    host = SimpleNamespace(_format_user_turn_content=lambda t: t.text, _showing_bound=lambda: False,
                           _live_activity=Mock(), _turn_is_followthrough=False,
                           _commit_recorded_user_turn=Mock(), _record_history=Mock(), _finish_current_turn=Mock())
    turn = UserTurn(source="text", text="Implement every example in requested-folder")
    MainWindow._continue_user_turn_bound(host, turn, "local", True, PreparedAttachments([item]))
    host._commit_recorded_user_turn.assert_called_once()
    assert "requested-folder" in host._commit_recorded_user_turn.call_args.kwargs["model_content"]
    host._finish_current_turn.assert_not_called()


def test_followup_preview_uses_reference_and_changed_file_is_reread(tmp_path):
    from iris.runtime.attachment_context import prepare_attachments
    from iris.runtime.attachment_store import AttachmentStore
    store = AttachmentStore()
    path = text_pdf(tmp_path / "generic.pdf")
    first = prepare_attachments([str(path)], store=store)
    assert "console.log" in first.attachments[0].text
    second = prepare_attachments([], store=store)
    assert "console.log" not in second.model_content("continue")
    assert all(r["delivery"] == "none" for r in second.attachments[0].page_status)
    coverage = second.attachments[0].payload()["document_coverage"]
    assert not coverage["full_read"] and coverage["provided_full_pages"] == []
    assert coverage["additional_read_pages"] == list(range(1, second.attachments[0].total_pages + 1))
    path.unlink()
    text_pdf(path, 3)
    assert prepare_attachments([], store=store).attachments[0].total_pages == 3


@pytest.mark.parametrize("code", ["FILE_ACCESS_DENIED", "PDF_CORRUPTED", "EXTRACTION_CANCELLED"])
def test_nonrecoverable_failure_is_not_forwarded(code):
    from iris.runtime.attachment_context import Attachment, PreparedAttachments
    item = Attachment("a", "", "x.pdf", "application/pdf", attachment_id="a", total_pages=1, error_code=code)
    assert not PreparedAttachments([item]).can_continue


@pytest.mark.parametrize("vision_spec", [{}, {"model": "api:external:vision", "api_base_url": "https://example.invalid/v1"}])
def test_attachment_worker_routes_lab_request_into_normal_continuation(tmp_path, monkeypatch, vision_spec):
    from unittest.mock import Mock
    from iris.runtime.user_turn import UserTurn, UserTurnSource
    from iris.runtime.attachment_store import AttachmentStore
    from iris.ui.window.main_window import MainWindow
    from iris.ui.workers.attachment_worker import AttachmentWorker
    host = Mock()
    host._sending_followthrough = False
    host._hermes_online = True
    host._use_hermes_backend.return_value = True
    host._try_local_wiki_save.return_value = False
    host._try_local_pinned_status.return_value = False
    host._try_local_extension_install.return_value = False
    host._material_vision_spec.return_value = vision_spec
    host._current_project_root.return_value = str(tmp_path)
    host._chat_session = SimpleNamespace(attachments=AttachmentStore())
    monkeypatch.setattr("iris.ui.window.main_window.freeze_turn_execution_context", lambda *a: None)
    monkeypatch.setattr("iris.runtime.chat_run_slot.choose_turn_model", lambda *a, **k: "local")
    monkeypatch.setattr("iris.ui.control_bindings.trusted_execution_context", lambda *a: SimpleNamespace(workspace_root=""))
    def synchronous_worker(*a, **k):
        k.pop("parent")
        worker = AttachmentWorker(*a, **k)
        worker.start = worker.run
        return worker
    monkeypatch.setattr("iris.ui.workers.attachment_worker.AttachmentWorker", synchronous_worker)
    request = "Create requested-folder and implement all lab examples in this PDF."
    turn = UserTurn(text=request, source=UserTurnSource.KEYBOARD, session_id=1,
                    attachments=(str(text_pdf(tmp_path / "generic.pdf")),))
    MainWindow._execute_user_turn_body(host, turn)
    host._continue_user_turn.assert_called_once()
    assert "console.log" in host._continue_user_turn.call_args.args[3].model_content(request)
    assert host._continue_user_turn.call_args.args[0] is turn
    assert host._chat_worker.image_reader is None


@pytest.mark.skipif(os.environ.get("IRIS_WAVE19_LIVE") != "1", reason="opt-in local model document tool smoke")
def test_live_local_model_reads_document_via_owned_engine(tmp_path):
    from iris.engine import Engine, EngineHome, InternalSidecar, TurnFinished
    from iris.engine._home import engine_python
    from iris.engine.types import ChatTranscript, StatelessTurn, CancelToken
    from iris.infrastructure.agent_runtime import iris_agent_home
    from iris.infrastructure.iris_agent_client import resolve_iris_agent_inference
    from iris.infrastructure.agent_tool_registry import speak_invoke_agent_tool
    from iris.infrastructure.speak_capability import bind_live_control_surface
    from iris.runtime.attachment_store import AttachmentStore
    from iris.system.control_surface import ActionRegistry
    from iris.system.execution_context import ExecutionContext
    from iris.ui.control_actions.wiki import register_wiki_actions
    store = AttachmentStore()
    store.attach([str(text_pdf(tmp_path / "generic.pdf"))])
    aid = next(iter(store.roots))
    registry = ActionRegistry()
    window = SimpleNamespace(_chat_session=SimpleNamespace(conversation_id="doc-smoke", attachments=store),
                             _chat=SimpleNamespace(current_model=lambda: ""), _settings=SimpleNamespace(ollama_model=""))
    register_wiki_actions(window, registry)
    installed = engine_python(EngineHome(iris_agent_home()))
    assert installed is not None
    engine = Engine(InternalSidecar(home=EngineHome(tmp_path / "engine")), staged_python=installed)
    invoked = []
    def invoke(action, args):
        result = speak_invoke_agent_tool(action, args)
        invoked.append((action, result))
        return result
    engine.bind_tool_handler(invoke)
    from iris.system.control_surface import MainThreadInvoker
    invoker = MainThreadInvoker()
    invoker.bind(lambda fn, _timeout: fn())
    bind_live_control_surface(SimpleNamespace(registry=registry, invoker=invoker, booting=False))
    try:
        turn = StatelessTurn(ChatTranscript.parse([{"role": "user", "content":
            f"Use content_extract with attachment_id={aid}, page_from=1, page_to=1. "
            "Report the exact filename shown on that PDF page. Do not guess."}]),
            resolve_iris_agent_inference("gpt-oss:20b"), CancelToken(),
            allowed_actions=frozenset({"content.extract"}),
            execution_context=ExecutionContext(session_id="doc-smoke", conversation_id="doc-smoke",
                workspace_root=str(tmp_path), source="desktop", principal="iris.desktop", inference_scope="local_ollama"))
        events = list(engine.run_turn(turn))
        assert isinstance(events[-1], TurnFinished), events[-1]
        assert "sample.ts" in events[-1].text
        assert any(action == "content.extract" and result["ok"] for action, result in invoked), invoked
    finally:
        engine.shutdown()
        bind_live_control_surface(None)


def test_mixed_image_code_quality_and_targeted_vision(tmp_path, monkeypatch):
    from tests.test_wave18_document_reliability import _pdf_with_image
    from iris.knowledge.content_extract import read_pdf_pages
    pdf = _pdf_with_image(tmp_path / "mixed.pdf", text_layer="A readable heading", image_text="const n = 42;")
    monkeypatch.setattr("iris.knowledge.content_extract._ocr_for_document", lambda *a: ('const damagedVariable = \ufffd;', ''))
    calls = []
    result = read_pdf_pages(pdf, vision_reader=lambda images: calls.append(images) or 'const x = 42;')
    assert len(calls) == 1
    assert result["structure"][0]["images"]
    assert result["page_status"][0]["ocr_attempted"]
    assert result["page_status"][0]["vision_attempted"]
    assert result["page_status"][0]["quality"] == "unverified"
    assert "const x = 42;" in result["text"]


def test_short_code_is_preserved_without_claiming_ocr_accuracy(tmp_path, monkeypatch):
    from tests.test_wave18_document_reliability import _pdf_with_image
    from iris.knowledge.content_extract import read_pdf_pages
    pdf = _pdf_with_image(tmp_path / "code.pdf", image_text="x += 1;")
    monkeypatch.setattr("iris.knowledge.content_extract._ocr_for_document", lambda *a: ('    x += 1;\n}', ''))
    result = read_pdf_pages(pdf)
    assert '    x += 1;\n}' in result["text"]
    assert result["page_status"][0]["quality"] == "unverified"
    assert result["page_status"][0]["vision_available"] is False


def test_table_geometry_and_columns_are_candidates(tmp_path):
    import pymupdf
    from iris.knowledge.content_extract import read_pdf_pages
    path = tmp_path / "table.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        for x in (40, 180, 320):
            page.draw_line((x, 80), (x, 180))
        for y in (80, 130, 180):
            page.draw_line((40, y), (320, y))
        for x, y, text in ((50, 100, "Name"), (190, 100, "Value"), (50, 150, "Item"), (190, 150, "42")):
            page.insert_text((x, y), text)
        doc.save(path)
    result = read_pdf_pages(path)
    table = result["structure"][0]["tables"][0]
    assert (table["rows"], table["columns"], table["status"]) == (2, 2, "candidate")


def test_vision_repair_is_bounded_and_no_vision_stays_unverified(tmp_path, monkeypatch):
    from tests.test_wave18_document_reliability import _pdf_with_image
    import pymupdf
    from iris.knowledge.content_extract import read_pdf_pages, VISION_PAGE_CAP
    single = _pdf_with_image(tmp_path / "single.pdf", image_text="code image")
    many = tmp_path / "many.pdf"
    with pymupdf.open(single) as source, pymupdf.open() as target:
        for _ in range(6):
            target.insert_pdf(source)
        target.save(many)
    monkeypatch.setattr("iris.knowledge.content_extract._ocr_for_document", lambda *a: ('const damagedVariable = \ufffd;', ''))
    calls = []
    result = read_pdf_pages(many, vision_reader=lambda images: calls.append(images) or 'const x = 42;')
    assert len(calls) == VISION_PAGE_CAP
    assert "vision_budget_exhausted" in result["page_status"][-1]["quality_warnings"]
    result = read_pdf_pages(single)
    assert "vision_unavailable" in result["page_status"][0]["quality_warnings"]
    assert result["page_status"][0]["quality"] == "unverified"
