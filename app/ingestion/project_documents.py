import hashlib
import logging
import os
import stat
from io import BytesIO
from pathlib import Path
from pathlib import PurePosixPath
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZipFile

from app.core.config import get_settings
from app.ingestion.chunking import chunk_text
from app.ingestion.loaders import MAX_UPLOAD_BYTES, SUPPORTED_EXTENSIONS, extract_text, normalize_source_path
from app.projects.repository import ProjectRepository
from app.retrieval.store import delete_document_version, upsert_project_version

logger = logging.getLogger(__name__)

MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 500
MAX_ARCHIVE_DOCUMENTS = 100
MAX_ARCHIVE_EXPANDED_BYTES = 50 * 1024 * 1024
MAX_BATCH_BYTES = 50 * 1024 * 1024


def _store_original(project_id: str, document_id: str, version_id: str, source: str, data: bytes) -> str:
    """Persist one immutable uploaded version below the configured data directory."""
    root = get_settings().project_upload_dir.resolve()
    relative = Path(project_id) / document_id / version_id / Path(*PurePosixPath(source).parts)
    destination = (root / relative).resolve()
    if not destination.is_relative_to(root):
        raise ValueError("Document path escapes the configured storage directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_name = None
    try:
        with NamedTemporaryFile(dir=destination.parent, prefix=".upload-", delete=False) as handle:
            temporary_name = handle.name
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, destination)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)
    return relative.as_posix()


def delete_stored_versions(storage_paths: list[str]) -> None:
    root = get_settings().project_upload_dir.resolve()
    for stored in storage_paths:
        relative = Path(stored)
        target = (root / relative).resolve()
        if not target.is_relative_to(root):
            raise ValueError("Stored document path escapes the configured storage directory")
        if target.is_file():
            target.unlink()
        parent = target.parent
        while parent != root and parent.is_relative_to(root):
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent


def unpack_document_archive(data: bytes) -> tuple[list[tuple[str, bytes]], list[str]]:
    if len(data) > MAX_ARCHIVE_BYTES:
        raise ValueError("Archive exceeds the 50 MiB upload limit")
    try:
        archive = ZipFile(BytesIO(data))
    except BadZipFile as exc:
        raise ValueError("Upload must be a valid ZIP archive") from exc

    documents: list[tuple[str, bytes]] = []
    skipped: list[str] = []
    with archive:
        entries = archive.infolist()
        if len(entries) > MAX_ARCHIVE_ENTRIES:
            raise ValueError("Archive contains too many entries")
        if sum(entry.file_size for entry in entries) > MAX_ARCHIVE_EXPANDED_BYTES:
            raise ValueError("Archive expands beyond the 50 MiB limit")

        seen: set[str] = set()
        for entry in entries:
            if entry.is_dir():
                continue
            if entry.flag_bits & 0x1:
                raise ValueError("Encrypted ZIP entries are not supported")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError("ZIP archives may not contain symbolic links")
            source = normalize_source_path(entry.filename, preserve_path=True)
            if source in seen:
                raise ValueError("Archive contains duplicate normalized paths")
            seen.add(source)

            suffix = PurePosixPath(source).suffix.lower()
            if suffix not in SUPPORTED_EXTENSIONS:
                skipped.append(source)
                continue
            if entry.file_size > MAX_UPLOAD_BYTES:
                raise ValueError(f"Document exceeds the 10 MiB limit: {source}")
            documents.append((source, archive.read(entry)))
            if len(documents) > MAX_ARCHIVE_DOCUMENTS:
                raise ValueError("Archive contains more than 100 supported documents")

    if not documents:
        raise ValueError("Archive contains no supported documents")
    return documents, skipped


def ingest_project_document(
    repository: ProjectRepository,
    project_id: str,
    source: str,
    data: bytes,
    text: str,
) -> dict:
    settings = get_settings()
    checksum = hashlib.sha256(data).hexdigest()
    document_id, version_id, previous_version_id = repository.begin_document_version(
        project_id,
        source,
        checksum,
        len(data),
    )
    stored_path = None
    try:
        stored_path = _store_original(project_id, document_id, version_id, source, data)
        if len(text) > settings.max_document_chars:
            raise ValueError("Extracted text exceeds the configured document limit")
        chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
        if not chunks:
            raise ValueError("Document contains no extractable text")

        count = upsert_project_version(
            project_id,
            document_id,
            version_id,
            source,
            checksum,
            chunks,
        )
        repository.complete_document_version(
            document_id,
            version_id,
            count,
            storage_path=stored_path,
        )
    except Exception as exc:
        repository.fail_document_version(document_id, version_id, type(exc).__name__)
        if stored_path:
            try:
                delete_stored_versions([stored_path])
            except OSError:
                logger.warning("Could not remove failed uploaded original")
        raise

    if previous_version_id:
        try:
            delete_document_version(project_id, document_id, previous_version_id)
        except Exception as exc:
            # The current-version filter excludes stale points even if cleanup is retried later.
            logger.warning("Could not clean up superseded document version (%s)", type(exc).__name__)

    return {
        "document_id": document_id,
        "version_id": version_id,
        "source": source,
        "checksum": checksum,
        "status": "indexed",
        "chunks_indexed": count,
        "size_bytes": len(data),
    }
