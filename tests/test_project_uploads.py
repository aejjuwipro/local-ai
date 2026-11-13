from io import BytesIO
import stat
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pytest

from app.ingestion import project_documents
from app.ingestion.project_documents import unpack_document_archive


def make_archive(entries):
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, content in entries:
            if isinstance(name, ZipInfo):
                archive.writestr(name, content)
            else:
                archive.writestr(name, content)
    return output.getvalue()


def test_archive_preserves_individual_relative_document_paths():
    archive = make_archive(
        [
            ("design/overview.md", "overview"),
            ("planning/roadmap.txt", "roadmap"),
            (".DS_Store", "ignored"),
        ]
    )

    documents, skipped = unpack_document_archive(archive)

    assert documents == [
        ("design/overview.md", b"overview"),
        ("planning/roadmap.txt", b"roadmap"),
    ]
    assert skipped == [".DS_Store"]


def test_archive_rejects_path_traversal():
    archive = make_archive([("../outside.md", "should not escape")])

    with pytest.raises(ValueError, match="unsafe"):
        unpack_document_archive(archive)


def test_archive_rejects_symbolic_links():
    link = ZipInfo("docs/link.md")
    link.create_system = 3
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    archive = make_archive([(link, "target.md")])

    with pytest.raises(ValueError, match="symbolic links"):
        unpack_document_archive(archive)


def test_originals_are_stored_per_document_version_and_deleted_in_scope(tmp_path, monkeypatch):
    monkeypatch.setattr(
        project_documents,
        "get_settings",
        lambda: type("Settings", (), {"project_upload_dir": tmp_path})(),
    )
    first = project_documents._store_original("p1", "d1", "v1", "folder/brief.md", b"first")
    second = project_documents._store_original("p1", "d1", "v2", "folder/brief.md", b"second")
    other = project_documents._store_original("p2", "d2", "v1", "folder/brief.md", b"other")

    assert (tmp_path / first).read_bytes() == b"first"
    assert (tmp_path / second).read_bytes() == b"second"
    assert (tmp_path / other).read_bytes() == b"other"

    project_documents.delete_stored_versions([first, second])

    assert not (tmp_path / first).exists()
    assert not (tmp_path / second).exists()
    assert (tmp_path / other).read_bytes() == b"other"
