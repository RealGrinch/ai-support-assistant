"""Generate the sample PDF and DOCX knowledge-base files.

Run from the repository root after installing the package:
    python examples/generate_office_samples.py
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

ROOT = Path(__file__).resolve().parent / "kb"


def write_pdf(path: Path, pages: list[str]) -> None:
    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=612, height=792)
        stream = DecodedStreamObject()
        safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream.set_data(f"BT /F1 12 Tf 50 740 Td ({safe}) Tj ET".encode("latin-1", "replace"))
        page[NameObject("/Contents")] = stream
        fonts = DictionaryObject(
            {
                NameObject("/F1"): DictionaryObject(
                    {
                        NameObject("/Type"): NameObject("/Font"),
                        NameObject("/Subtype"): NameObject("/Type1"),
                        NameObject("/BaseFont"): NameObject("/Helvetica"),
                    }
                )
            }
        )
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): fonts})
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        writer.write(handle)


def write_docx(path: Path, paragraphs: list[str]) -> None:
    document = Document()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    path.parent.mkdir(parents=True, exist_ok=True)
    document.save(path)


def main() -> None:
    write_pdf(
        ROOT / "en" / "warranty-card.pdf",
        [
            "Cedar Lane Goods warranty card. Lamps carry a 12-month warranty.",
            "Warranty inspection takes up to 10 business days after the studio receives the item.",
        ],
    )
    write_docx(
        ROOT / "ru" / "rekvizity.docx",
        [
            "Реквизиты для счетов «Кедровой Лавки».",
            "Счёт для организации оплачивается в течение 5 рабочих дней.",
            "В комментарии к заказу укажите юридическое название и налоговый идентификатор.",
        ],
    )


if __name__ == "__main__":
    main()
