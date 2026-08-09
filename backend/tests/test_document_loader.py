from io import BytesIO

import pytest

from app.core.document_loader import (
    DocumentLoader,
    DocumentReadError,
    UnsupportedDocumentTypeError,
    load_document,
)


def test_loads_utf8_text_file(tmp_path):
    document = tmp_path / "notes.txt"
    document.write_text("Hello, RAG-OPS!", encoding="utf-8")

    assert load_document(document) == "Hello, RAG-OPS!"


def test_loads_markdown_file(tmp_path):
    document = tmp_path / "guide.MD"
    document.write_text("# Title\n\nSome content.", encoding="utf-8")

    assert DocumentLoader.load(document) == "# Title\n\nSome content."


def test_loads_text_upload_stream():
    upload = BytesIO(b"Text sent from an upload.")

    assert load_document(upload, filename="upload.txt") == "Text sent from an upload."


def test_loads_text_from_pdf_pages(tmp_path, monkeypatch):
    document = tmp_path / "report.pdf"
    document.write_bytes(b"placeholder PDF bytes")

    class Page:
        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class Reader:
        def __init__(self, source):
            self.pages = [Page("First page"), Page(None), Page("Last page")]

    monkeypatch.setattr("app.core.document_loader.PdfReader", Reader)

    assert load_document(document) == "First page\n\nLast page"


def test_rejects_unsupported_document_type(tmp_path):
    document = tmp_path / "data.docx"
    document.write_bytes(b"not a docx")

    with pytest.raises(UnsupportedDocumentTypeError, match="Unsupported document type"):
        load_document(document)


def test_reports_missing_file():
    with pytest.raises(DocumentReadError, match="does not exist"):
        load_document("missing.pdf")
