import pytest

from app.ingestion.loaders import extract_text


def test_text_loader_returns_text_and_basename_only():
    text, source = extract_text("private/guide.txt", b"hello\nworld")

    assert text == "hello\nworld"
    assert source == "guide.txt"


def test_text_loader_rejects_parent_traversal():
    with pytest.raises(ValueError, match="unsafe"):
        extract_text("../guide.txt", b"hello")


def test_text_loader_rejects_unsupported_type():
    with pytest.raises(ValueError, match="Supported document types"):
        extract_text("payload.exe", b"not a document")


def test_text_loader_rejects_empty_content():
    with pytest.raises(ValueError, match="No text"):
        extract_text("empty.md", b"  \n")
