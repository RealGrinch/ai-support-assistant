"""Load Markdown, TXT, PDF and DOCX knowledge-base files."""

from __future__ import annotations

from pathlib import Path

from support_assistant.exceptions import IngestionError
from support_assistant.models import DocumentPage

SUPPORTED_SUFFIXES = {".md", ".markdown", ".txt", ".pdf", ".docx"}
_DOCX_CHARS_PER_PAGE = 1800


def load_directory(root: Path) -> list[DocumentPage]:
    if not root.exists():
        raise IngestionError(f"Knowledge base directory does not exist: {root}")
    pages: list[DocumentPage] = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            pages.extend(load_file(path, root=root))
    return pages


def load_file(path: Path, root: Path | None = None) -> list[DocumentPage]:
    suffix = path.suffix.lower()
    source = _source_name(path, root)
    try:
        if suffix in {".md", ".markdown", ".txt"}:
            return _load_text(path, source, "text/markdown" if suffix != ".txt" else "text/plain")
        if suffix == ".pdf":
            return _load_pdf(path, source)
        if suffix == ".docx":
            return _load_docx(path, source)
    except IngestionError:
        raise
    except Exception as exc:
        raise IngestionError(f"Failed to read {path}: {exc}") from exc
    raise IngestionError(f"Unsupported file type: {path.suffix}")


def _source_name(path: Path, root: Path | None) -> str:
    if root is None:
        return path.name
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return path.name


def _load_text(path: Path, source: str, content_type: str) -> list[DocumentPage]:
    text = path.read_text(encoding="utf-8")
    is_markdown = path.suffix.lower() in {".md", ".markdown"}
    sections = _split_markdown_pages(text) if is_markdown else [text]
    pages: list[DocumentPage] = []
    for index, section in enumerate(sections, start=1):
        cleaned = section.strip()
        if cleaned:
            pages.append(
                DocumentPage(source=source, page=index, text=cleaned, content_type=content_type)
            )
    return pages


def _split_markdown_pages(text: str) -> list[str]:
    """Treat top-level headings as logical pages so citations stay readable."""
    lines = text.splitlines()
    sections: list[list[str]] = []
    current: list[str] = []
    for line in lines:
        if line.startswith("# ") and current:
            sections.append(current)
            current = [line]
        else:
            current.append(line)
    if current:
        sections.append(current)
    return ["\n".join(section) for section in sections] or [text]


def _load_pdf(path: Path, source: str) -> list[DocumentPage]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages: list[DocumentPage] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(
                DocumentPage(
                    source=source,
                    page=index,
                    text=text,
                    content_type="application/pdf",
                )
            )
    return pages


def _load_docx(path: Path, source: str) -> list[DocumentPage]:
    from docx import Document

    document = Document(str(path))
    paragraphs = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]
    pages: list[DocumentPage] = []
    buffer: list[str] = []
    size = 0
    page_number = 1
    for paragraph in paragraphs:
        if paragraph == "\f" or paragraph == "---PAGE---":
            if buffer:
                pages.append(
                    DocumentPage(
                        source=source,
                        page=page_number,
                        text="\n".join(buffer),
                        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                )
                page_number += 1
                buffer = []
                size = 0
            continue
        buffer.append(paragraph)
        size += len(paragraph)
        if size >= _DOCX_CHARS_PER_PAGE:
            pages.append(
                DocumentPage(
                    source=source,
                    page=page_number,
                    text="\n".join(buffer),
                    content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            )
            page_number += 1
            buffer = []
            size = 0
    if buffer:
        pages.append(
            DocumentPage(
                source=source,
                page=page_number,
                text="\n".join(buffer),
                content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        )
    return pages
