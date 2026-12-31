from pathlib import Path

from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from support_assistant.ingest.loaders import load_directory, load_file


def test_load_sample_kb_markdown_and_txt() -> None:
    root = Path(__file__).resolve().parents[1] / "examples" / "kb"
    pages = load_directory(root)
    sources = {page.source for page in pages}
    assert "en/delivery.md" in sources
    assert "ru/returns.md" in sources
    assert "en/faq.txt" in sources
    assert any("14 days" in page.text for page in pages)
    assert any("14 дней" in page.text for page in pages)
    assert "en/warranty-card.pdf" in sources
    assert "ru/rekvizity.docx" in sources


def test_load_pdf_keeps_page_numbers(tmp_path: Path) -> None:
    path = tmp_path / "policy.pdf"
    _write_simple_pdf(path, ["Warranty lasts 12 months.", "Inspection takes 10 days."])
    pages = load_file(path)
    assert [page.page for page in pages] == [1, 2]
    assert "12 months" in pages[0].text
    assert pages[0].source == "policy.pdf"


def test_load_docx(tmp_path: Path) -> None:
    path = tmp_path / "payment.docx"
    document = Document()
    document.add_paragraph("Company invoices are due within 5 business days.")
    document.save(path)
    pages = load_file(path)
    assert pages[0].page == 1
    assert "5 business days" in pages[0].text


def _write_simple_pdf(path: Path, pages: list[str]) -> None:
    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=300, height=300)
        stream = DecodedStreamObject()
        content = f"BT /F1 12 Tf 40 250 Td ({text}) Tj ET".encode("latin-1")
        stream.set_data(content)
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
        page[NameObject("/MediaBox")] = page.mediabox
    with path.open("wb") as handle:
        writer.write(handle)
