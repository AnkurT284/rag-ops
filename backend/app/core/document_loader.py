"""Document text extraction for ingestion-supported file formats."""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO, Union

from pypdf import PdfReader


SupportedDocument = Union[str, Path, BinaryIO]


class DocumentLoaderError(Exception):
    """Base error raised while reading an ingestion document."""


class UnsupportedDocumentTypeError(DocumentLoaderError):
    """Raised when a document extension is not supported."""


class DocumentReadError(DocumentLoaderError):
    """Raised when a supported document cannot be read or extracted."""


class DocumentLoader:
    """Load text from PDF, plain-text, and Markdown documents."""

    _TEXT_EXTENSIONS = {".txt", ".md", ".markdown"}
    _PDF_EXTENSION = ".pdf"

    @classmethod
    def load(cls, document: SupportedDocument, *, filename: str | None = None) -> str:
        """Extract text from a path or binary stream.

        Streams require ``filename`` so their document type can be determined.
        """
        path, source_name = cls._resolve_source(document, filename)
        extension = Path(source_name).suffix.lower()

        if extension == cls._PDF_EXTENSION:
            return cls._load_pdf(path if path is not None else document)
        if extension in cls._TEXT_EXTENSIONS:
            return cls._load_text(path if path is not None else document)

        supported = ", ".join(sorted(cls._TEXT_EXTENSIONS | {cls._PDF_EXTENSION}))
        raise UnsupportedDocumentTypeError(
            f"Unsupported document type '{extension or '<none>'}'. Supported types: {supported}."
        )

    @staticmethod
    def _resolve_source(
        document: SupportedDocument, filename: str | None,
    ) -> tuple[Path | None, str]:
        if isinstance(document, (str, Path)):
            path = Path(document)
            if not path.is_file():
                raise DocumentReadError(f"Document does not exist or is not a file: {path}")
            return path, path.name

        source_name = filename or getattr(document, "name", None)
        if not source_name:
            raise UnsupportedDocumentTypeError("A filename is required when loading a file stream.")
        return None, str(source_name)

    @staticmethod
    def _load_text(source: Path | BinaryIO) -> str:
        try:
            if isinstance(source, Path):
                return source.read_text(encoding="utf-8-sig")

            source.seek(0)
            content = source.read()
            return content.decode("utf-8-sig") if isinstance(content, bytes) else content
        except (OSError, UnicodeDecodeError) as exc:
            raise DocumentReadError("Unable to read UTF-8 text document.") from exc

    @staticmethod
    def _load_pdf(source: Path | BinaryIO) -> str:
        try:
            if not isinstance(source, Path):
                source.seek(0)
            reader = PdfReader(source)
            return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        except Exception as exc:
            raise DocumentReadError("Unable to extract text from PDF document.") from exc


def load_document(document: SupportedDocument, *, filename: str | None = None) -> str:
    """Extract document text using the default document loader."""
    return DocumentLoader.load(document, filename=filename)
