"""W18-08 PDF extraction contracts independent of GUI and model output."""

from io import BytesIO
from pathlib import Path

import pytest

from iris.knowledge._ffc05_pdf_fixture import ffc05_page_marker, write_ffc05_201p_pdf
from iris.knowledge.content_extract import DocumentExtractionError, read_pdf_pages


def _image(text: str, *, korean: bool = False) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1200, 260), "white")
    if korean:
        font_path = Path(r"C:\Windows\Fonts\malgun.ttf")
        if not font_path.is_file():
            pytest.skip("Korean fixture font unavailable")
        font = ImageFont.truetype(str(font_path), 80)
    else:
        try:
            font = ImageFont.truetype("arial.ttf", 80)
        except OSError:
            font = ImageFont.truetype("DejaVuSans.ttf", 80)
    ImageDraw.Draw(image).text((40, 60), text, fill="black", font=font)
    stream = BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def _pdf_with_image(path, *, text_layer="", image_text="", korean=False, rotation=0):
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=650, height=250)
    if text_layer:
        page.insert_text((30, 36), text_layer)
    if image_text:
        page.insert_image(pymupdf.Rect(20, 70, 630, 202), stream=_image(image_text, korean=korean))
    if rotation:
        page.set_rotation(rotation)
    doc.save(path)
    doc.close()
    return path


@pytest.fixture
def long_pdf(tmp_path):
    return write_ffc05_201p_pdf(tmp_path / "long.pdf")


@pytest.mark.parametrize("start,end", [(88, 87), (202, 87), (87, 0), (0, 87), (87, 202)])
def test_explicit_invalid_page_window_never_reads_other_pages(long_pdf, start, end):
    with pytest.raises(DocumentExtractionError) as raised:
        read_pdf_pages(long_pdf, page_from=start, page_to=end)
    assert raised.value.code == "PDF_PAGE_RANGE_INVALID"
    assert raised.value.total_pages == 201


def test_page_87_only_excludes_unread_pages(long_pdf):
    result = read_pdf_pages(long_pdf, page_from=87, page_to=87)
    assert ffc05_page_marker(87) in result["text"]
    assert ffc05_page_marker(86) not in result["text"]
    assert ffc05_page_marker(88) not in result["text"]
    assert len(result["page_status"]) == 201
    assert result["page_status"][86]["kind"] == "text"
    assert all(row["kind"] == "unread" for i, row in enumerate(result["page_status"]) if i != 86)
    assert result["incomplete"] is True


def test_explicit_pdf_page_request_defers_eager_attachment_body(long_pdf, monkeypatch):
    from iris.runtime.attachment_context import prepare_attachments

    def unexpected_extract(*_args, **_kwargs):
        raise AssertionError("full PDF must not be extracted before the page tool call")

    monkeypatch.setattr("iris.runtime.attachment_context._extract_pdf", unexpected_extract)
    prepared = prepare_attachments(
        [str(long_pdf)], query="Use content_extract page_from=87, page_to=87"
    )
    item = prepared.attachments[0]
    assert item.error == ""
    assert item.truncated and item.incomplete
    assert item.attachment_id
    assert len(prepared.model_content("page 87")) < 1500
    assert ffc05_page_marker(87) not in prepared.model_content("page 87")


@pytest.mark.parametrize(
    "text,korean,marker",
    [("문서 검증 7284", True, "문서"), ("IRIS DOCUMENT 7284", False, "DOCUMENT")],
)
def test_scanned_pdf_real_ocr(tmp_path, text, korean, marker):
    from iris.knowledge.content_extract import _ensure_tesseract

    try:
        _, _, available = _ensure_tesseract()
    except DocumentExtractionError:
        pytest.skip("Tesseract unavailable")
    if not {"kor", "eng"}.issubset(available):
        pytest.skip("Korean and English OCR language data unavailable")
    pdf = _pdf_with_image(tmp_path / "scan.pdf", image_text=text, korean=korean)
    result = read_pdf_pages(pdf)
    assert marker in ("".join(result["text"].split()) if korean else result["text"])
    assert result["ocr_used"] is True
    assert result["page_status"][0]["kind"] == "ocr"
    assert result["page_status"][0].get("error_code", "") == ""


def test_mixed_text_and_raster_pdf_reads_both(tmp_path):
    pdf = _pdf_with_image(
        tmp_path / "mixed.pdf",
        text_layer="IRIS LONG TEXT LAYER FOR DOCUMENT RELIABILITY CHECK",
        image_text="RASTER MARKER 7284",
    )
    result = read_pdf_pages(pdf)
    assert "IRIS LONG TEXT LAYER" in result["text"]
    assert "RASTER MARKER" in result["text"]
    assert result["page_status"][0]["kind"] == "hybrid"


def test_rotated_text_page_preserves_page_number_and_content(tmp_path):
    pdf = _pdf_with_image(tmp_path / "rotated.pdf", text_layer="ROTATED PAGE MARKER 7284", rotation=90)
    result = read_pdf_pages(pdf)
    assert "[쪽 1]" in result["text"]
    assert "ROTATED PAGE MARKER 7284" in result["text"]
    assert result["page_status"][0]["kind"] == "text"
