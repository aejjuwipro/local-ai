from app.projects.repository import ProjectRepository


def test_projects_and_documents_are_individually_versioned(tmp_path):
    repository = ProjectRepository(tmp_path / "projects.sqlite3")
    first_project = repository.create_project("Alpha")
    second_project = repository.create_project("Beta")

    first_doc, first_version, previous = repository.begin_document_version(
        first_project["project_id"], "docs/overview.md", "hash-a", 10
    )
    assert previous is None
    repository.complete_document_version(first_doc, first_version, 2)

    second_doc, second_version, _ = repository.begin_document_version(
        first_project["project_id"], "docs/overview.md", "hash-b", 11
    )
    repository.complete_document_version(second_doc, second_version, 3)

    other_doc, other_version, _ = repository.begin_document_version(
        second_project["project_id"], "docs/overview.md", "hash-c", 12
    )
    repository.complete_document_version(other_doc, other_version, 1)

    assert first_doc == second_doc
    assert first_doc != other_doc
    assert second_version != first_version
    assert repository.get_indexed_versions(first_project["project_id"]) == [
        {
            "document_id": first_doc,
            "source": "docs/overview.md",
            "version_id": second_version,
            "checksum": "hash-b",
        }
    ]
    assert repository.list_documents(first_project["project_id"])[0]["chunk_count"] == 3


def test_failed_reindex_keeps_previous_version_active(tmp_path):
    repository = ProjectRepository(tmp_path / "projects.sqlite3")
    project = repository.create_project("Alpha")
    project_id = project["project_id"]
    document_id, version_id, _ = repository.begin_document_version(
        project_id, "guide.txt", "good", 4
    )
    repository.complete_document_version(document_id, version_id, 1)

    failed_doc, failed_version, previous = repository.begin_document_version(
        project_id, "guide.txt", "bad", 3
    )
    repository.fail_document_version(failed_doc, failed_version, "ValueError")

    assert failed_doc == document_id
    assert previous == version_id
    assert repository.get_indexed_versions(project_id)[0]["version_id"] == version_id
    assert repository.list_documents(project_id)[0]["status"] == "indexed"


def test_selected_document_must_belong_to_project_and_be_indexed(tmp_path):
    repository = ProjectRepository(tmp_path / "projects.sqlite3")
    project = repository.create_project("Alpha")
    other = repository.create_project("Beta")
    doc_id, version_id, _ = repository.begin_document_version(
        other["project_id"], "guide.txt", "hash", 4
    )
    repository.complete_document_version(doc_id, version_id, 1)

    try:
        repository.get_indexed_versions(project["project_id"], [doc_id])
    except ValueError as exc:
        assert "not indexed in this project" in str(exc)
    else:
        raise AssertionError("cross-project document selection should be rejected")


def test_original_storage_path_is_tracked_per_document_version(tmp_path):
    repository = ProjectRepository(tmp_path / "projects.sqlite3")
    project = repository.create_project("Alpha")
    document_id, version_id, _ = repository.begin_document_version(
        project["project_id"], "folder/guide.md", "hash", 4
    )
    storage_path = f"{project['project_id']}/{document_id}/{version_id}/folder/guide.md"

    repository.complete_document_version(
        document_id, version_id, 1, storage_path=storage_path
    )

    assert repository.get_document_storage_paths(project["project_id"], document_id) == [storage_path]
