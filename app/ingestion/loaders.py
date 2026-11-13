from io import BytesIO
from pathlib import PurePosixPath
import re
from zipfile import ZipFile

from docx import Document as WordDocument
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_DOCX_EXPANDED_BYTES = 50 * 1024 * 1024


def normalize_source_path(filename: str, preserve_path: bool = False) -> str:
    normalized = filename.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or re.match(r"^[A-Za-z]:", normalized):
        raise ValueError("Document source path must be relative")
    if any(part in {"..", ""} for part in path.parts):
        raise ValueError("Document source path contains an unsafe component")
    parts = [part for part in path.parts if part != "."]
    if not parts:
        raise ValueError("Document source path is empty")
    result = "/".join(parts if preserve_path else parts[-1:])
    if len(result) > 1_024:
        raise ValueError("Document source path is too long")
    return result


def extract_text(
    filename: str,
    data: bytes,
    *,
    preserve_path: bool = False,
) -> tuple[str, str]:
    """Extract text from supported uploaded documents and return a safe label."""
    safe_name = normalize_source_path(filename, preserve_path=preserve_path)
    suffix = PurePosixPath(safe_name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError("Supported document types are .txt, .md, .pdf, and .docx")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Document exceeds the 10 MiB upload limit")

    if suffix in {".txt", ".md"}:
        text = data.decode("utf-8-sig")
    elif suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        with ZipFile(BytesIO(data)) as archive:
            members = archive.infolist()
            if len(members) > 2_000 or sum(item.file_size for item in members) > MAX_DOCX_EXPANDED_BYTES:
                raise ValueError("DOCX document expands beyond the supported size")
        document = WordDocument(BytesIO(data))
        text = "\n".join(paragraph.text for paragraph in document.paragraphs)

    if not text.strip():
        raise ValueError("No text could be extracted from the document")
    return text, safe_name
