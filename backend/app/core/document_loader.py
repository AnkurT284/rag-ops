from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


class DocumentLoaderError(RuntimeError):
    pass


class UnsupportedDocumentTypeError(DocumentLoaderError):
    pass


@dataclass(slots=True)
class LoadedDocument:
    source_path: Path
    filename: str
    extension: str
    mime_type: str
    text: str
    page_count: Optional[int] = None
    loader: str = "text"


class DocumentLoader:
    SUPPORTED_TEXT_EXTENSIONS = {".txt", ".md", ".markdown", ".mdown", ".mkd"}
    SUPPORTED_EXTENSIONS = SUPPORTED_TEXT_EXTENSIONS | {".pdf"}

    def load(self, path: str | Path) -> LoadedDocument:
        source_path = Path(path)
        if not source_path.exists():
            raise FileNotFoundError(f"Document not found: {source_path}")

        extension = source_path.suffix.lower()
        if extension not in self.SUPPORTED_EXTENSIONS:
            raise UnsupportedDocumentTypeError(
                f"Unsupported document type: {extension or '<none>'}"
            )

        if extension == ".pdf":
            text, page_count, loader = self._load_pdf(source_path)
            mime_type = "application/pdf"
        else:
            text = self._load_text(source_path)
            page_count = None
            loader = "text"
            mime_type = (
                "text/markdown"
                if extension in self.SUPPORTED_TEXT_EXTENSIONS - {".txt"}
                else "text/plain"
            )

        return LoadedDocument(
            source_path=source_path,
            filename=source_path.name,
            extension=extension,
            mime_type=mime_type,
            text=self._normalize_text(text),
            page_count=page_count,
            loader=loader,
        )

    def _load_text(self, path: Path) -> str:
        encodings = ("utf-8-sig", "utf-8", "latin-1")
        last_error: UnicodeDecodeError | None = None

        for encoding in encodings:
            try:
                return path.read_text(encoding=encoding)
            except UnicodeDecodeError as exc:
                last_error = exc

        raise DocumentLoaderError(f"Unable to decode text file: {path}") from last_error

    def _load_pdf(self, path: Path) -> tuple[str, Optional[int], str]:
        data = path.read_bytes()

        try:
            from pypdf import PdfReader

            with io.BytesIO(data) as buffer:
                reader = PdfReader(buffer)
                pages = [(page.extract_text() or "") for page in reader.pages]
            return "\n".join(pages), len(pages), "pypdf"
        except ImportError:
            text = self._extract_pdf_text_fallback(data)
            return text, self._count_pdf_pages(data), "fallback"
        except Exception as exc:  # pragma: no cover - defensive guard for malformed PDFs
            raise DocumentLoaderError(f"Failed to load PDF document: {path}") from exc

    def _extract_pdf_text_fallback(self, data: bytes) -> str:
        stream_pattern = re.compile(rb"stream\s*(.*?)\s*endstream", re.S)
        literal_pattern = re.compile(r"\((?:\\.|[^\\()])*\)")
        text_parts: list[str] = []

        for stream_match in stream_pattern.finditer(data):
            stream_bytes = stream_match.group(1)
            stream_text = stream_bytes.decode("latin-1", errors="ignore")
            for literal_match in literal_pattern.finditer(stream_text):
                extracted = literal_match.group(0)[1:-1]
                text_parts.append(self._unescape_pdf_literal(extracted))

        if text_parts:
            return "\n".join(text_parts)

        return data.decode("latin-1", errors="ignore")

    def _count_pdf_pages(self, data: bytes) -> Optional[int]:
        count = len(re.findall(rb"/Type\s*/Page\b(?!s)", data))
        return count or None

    def _unescape_pdf_literal(self, value: str) -> str:
        replacements = {
            r"\\": "\\",
            r"\(": "(",
            r"\)": ")",
            r"\n": "\n",
            r"\r": "\r",
            r"\t": "\t",
            r"\b": "\b",
            r"\f": "\f",
        }

        result = value
        for escaped, replacement in replacements.items():
            result = result.replace(escaped, replacement)
        return result

    def _normalize_text(self, text: str) -> str:
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        normalized = re.sub(r"\n{3,}", "\n\n", normalized)
        return normalized.strip()
