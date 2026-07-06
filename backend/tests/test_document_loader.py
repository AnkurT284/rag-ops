from pathlib import Path

import pytest

from app.core.document_loader import (
    DocumentLoader,
    UnsupportedDocumentTypeError,
)


def escape_pdf_literal(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
        .replace("\n", "\\n")
    )


def build_minimal_pdf_bytes(text: str) -> bytes:
    stream_text = f"BT /F1 12 Tf 72 72 Td ({escape_pdf_literal(text)}) Tj ET"
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n"
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\n"
            b"endobj\n"
        ),
        (
            f"4 0 obj\n<< /Length {len(stream_text)} >>\nstream\n{stream_text}\nendstream\nendobj\n".encode(
                "ascii"
            )
        ),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    parts = [b"%PDF-1.4\n"]
    offsets = [0]
    current_offset = len(parts[0])

    for obj in objects:
        offsets.append(current_offset)
        parts.append(obj)
        current_offset += len(obj)

    xref_start = current_offset
    xref_lines = [b"xref\n0 6\n0000000000 65535 f \n"]
    for offset in offsets[1:]:
        xref_lines.append(f"{offset:010d} 00000 n \n".encode("ascii"))

    trailer = (
        f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n".encode(
            "ascii"
        )
    )

    return b"".join(parts + xref_lines + [trailer])


def test_load_text_file(tmp_path: Path) -> None:
    file_path = tmp_path / "notes.txt"
    file_path.write_text("Hello rag-ops\n\nThis is a plain text document.", encoding="utf-8")

    document = DocumentLoader().load(file_path)

    assert document.filename == "notes.txt"
    assert document.extension == ".txt"
    assert document.mime_type == "text/plain"
    assert document.page_count is None
    assert document.loader == "text"
    assert document.text == "Hello rag-ops\n\nThis is a plain text document."


def test_load_markdown_file(tmp_path: Path) -> None:
    file_path = tmp_path / "guide.md"
    file_path.write_text("# Title\n\n- item one\n- item two", encoding="utf-8")

    document = DocumentLoader().load(file_path)

    assert document.extension == ".md"
    assert document.mime_type == "text/markdown"
    assert document.text == "# Title\n\n- item one\n- item two"


def test_load_pdf_file_without_pypdf(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.pdf"
    file_path.write_bytes(build_minimal_pdf_bytes("Hello PDF"))

    document = DocumentLoader().load(file_path)

    assert document.extension == ".pdf"
    assert document.mime_type == "application/pdf"
    assert document.loader in {"fallback", "pypdf"}
    assert document.page_count == 1
    assert "Hello PDF" in document.text


def test_rejects_unsupported_extension(tmp_path: Path) -> None:
    file_path = tmp_path / "image.png"
    file_path.write_bytes(b"not a real image")

    with pytest.raises(UnsupportedDocumentTypeError):
        DocumentLoader().load(file_path)


def test_missing_file_raises() -> None:
    with pytest.raises(FileNotFoundError):
        DocumentLoader().load("/tmp/does-not-exist.txt")
