import pytest

from app.ingestion.chunking import chunk_text


def test_chunk_text_normalizes_whitespace_and_splits_long_text():
    chunks = chunk_text("word " * 40, size=32, overlap=5)

    assert len(chunks) > 1
    assert all(0 < len(chunk) <= 32 for chunk in chunks)
    assert all("  " not in chunk for chunk in chunks)


def test_chunk_text_returns_empty_for_blank_input():
    assert chunk_text(" \n\t ", size=100, overlap=10) == []


@pytest.mark.parametrize(
    ("size", "overlap"),
    [(0, 0), (10, 10), (10, -1)],
)
def test_chunk_text_rejects_invalid_bounds(size, overlap):
    with pytest.raises(ValueError):
        chunk_text("some text", size=size, overlap=overlap)
