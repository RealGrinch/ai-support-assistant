from support_assistant.chunking.splitter import TextSplitter, chunk_pages
from support_assistant.models import DocumentPage


def test_splitter_respects_size_and_overlap() -> None:
    splitter = TextSplitter(chunk_size=80, chunk_overlap=20)
    text = " ".join(f"token{i:02d}" for i in range(40))
    chunks = splitter.split_text(text)
    assert len(chunks) >= 2
    assert all(len(chunk) <= 80 + 20 for chunk in chunks)
    assert chunks[0][-10:] in chunks[1] or any(
        token in chunks[1] for token in chunks[0].split()[-3:]
    )


def test_chunk_pages_keeps_source_and_page() -> None:
    pages = [
        DocumentPage(
            source="en/returns.md",
            page=2,
            text="Return within 14 days.",
            content_type="text/markdown",
        )
    ]
    chunks = chunk_pages(pages, TextSplitter(chunk_size=200, chunk_overlap=20))
    assert len(chunks) == 1
    assert chunks[0].source == "en/returns.md"
    assert chunks[0].page == 2
    assert chunks[0].metadata["page"] == 2
