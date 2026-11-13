import asyncio

from app.api import projects
from app.projects.repository import ProjectRepository


def test_project_document_batch_keeps_relative_paths_independent(tmp_path, monkeypatch):
    repository = ProjectRepository(tmp_path / "projects.sqlite3")
    project = repository.create_project("Alpha")

    async def direct_thread_call(function, *args, **kwargs):
        return function(*args, **kwargs)

    def fake_ingest(_repository, project_id, source, data, text):
        return {
            "project_id": project_id,
            "document_id": source,
            "version_id": f"version-{source}",
            "source": source,
            "status": "indexed",
            "chunks_indexed": 1,
            "size_bytes": len(data),
            "text_seen": text,
        }

    monkeypatch.setattr(projects, "run_in_threadpool", direct_thread_call)
    monkeypatch.setattr(projects, "ingest_project_document", fake_ingest)

    results = asyncio.run(
        projects._index_uploads(
            project["project_id"],
            [
                ("planning/brief.md", b"Planning content"),
                ("design/brief.md", b"Design content"),
            ],
            repository,
        )
    )

    assert [item["source"] for item in results] == [
        "planning/brief.md",
        "design/brief.md",
    ]
    assert [item["text_seen"] for item in results] == ["Planning content", "Design content"]
    assert all(item["status"] == "indexed" for item in results)


def test_project_chat_passes_only_project_current_versions(monkeypatch):
    project = {"project_id": "a" * 32, "name": "Alpha"}
    versions = [{"document_id": "doc-a", "version_id": "version-current"}]
    captured = {}

    class FakeRepository:
        def get_project(self, project_id):
            return project if project_id == project["project_id"] else None

        def get_indexed_versions(self, project_id, document_ids):
            assert project_id == project["project_id"]
            assert document_ids == ["doc-a"]
            return versions

    async def fake_invoke(state):
        captured.update(state)
        return {
            "answer": "The milestone is June.",
            "sources": [
                {
                    "source": "planning/brief.md",
                    "document_id": "doc-a",
                    "version_id": "version-current",
                    "evidence_ids": ["doc-a:version-current:0"],
                }
            ],
            "evidence": [{"evidence_id": "doc-a:version-current:0"}],
            "evidence_status": "passed",
            "mcp_tools_used": [],
            "langchain_methods_used": ["OllamaEmbeddings.embed_query"],
        }

    monkeypatch.setattr(projects, "get_project_repository", lambda: FakeRepository())
    monkeypatch.setattr(projects, "invoke_project_rag", fake_invoke)

    response = asyncio.run(
        projects.chat_within_project(
            project["project_id"],
            projects.ProjectQuestion(question="When is the milestone?", document_ids=["doc-a"]),
        )
    )

    assert captured["project_id"] == project["project_id"]
    assert captured["current_versions"] == versions
    assert response["answer"] == "The milestone is June."
    assert response["document_ids"] == ["doc-a"]
    assert response["evidence_ids"] == ["doc-a:version-current:0"]


def test_project_without_indexed_documents_abstains_without_retrieval(monkeypatch):
    project = {"project_id": "b" * 32, "name": "Empty"}

    class FakeRepository:
        def get_project(self, _project_id):
            return project

        def get_indexed_versions(self, _project_id, _document_ids):
            return []

    def unexpected_graph_call(_state):
        raise AssertionError("graph should not run when no documents are indexed")

    monkeypatch.setattr(projects, "get_project_repository", lambda: FakeRepository())
    monkeypatch.setattr(projects, "invoke_project_rag", unexpected_graph_call)

    response = asyncio.run(
        projects.chat_within_project(
            project["project_id"],
            projects.ProjectQuestion(question="Question about empty project"),
        )
    )

    assert response["evidence_status"] == "no_documents"
    assert response["sources"] == []
    assert response["mcp_tools_used"] == []


def test_document_delete_targets_only_selected_project_document(monkeypatch):
    project = {"project_id": "c" * 32, "name": "Alpha"}
    captured = {}

    class FakeRepository:
        def get_project(self, _project_id):
            return project

        def get_document(self, _project_id, _document_id):
            return {"document_id": "doc-a"}

        def get_document_storage_paths(self, project_id, document_id):
            captured["storage_scope"] = (project_id, document_id)
            return ["project/doc/version/brief.md"]

        def delete_document_record(self, project_id, document_id):
            captured["metadata_scope"] = (project_id, document_id)
            return True

    monkeypatch.setattr(projects, "get_project_repository", lambda: FakeRepository())
    monkeypatch.setattr(
        projects,
        "delete_project_document",
        lambda project_id, document_id: captured.setdefault(
            "vector_scope", (project_id, document_id)
        ),
    )
    monkeypatch.setattr(
        projects,
        "delete_stored_versions",
        lambda paths: captured.setdefault("deleted_files", paths),
    )

    response = projects.delete_project_document_route(project["project_id"], "doc-a")

    assert response == {"status": "deleted", "document_id": "doc-a"}
    assert captured["vector_scope"] == (project["project_id"], "doc-a")
    assert captured["metadata_scope"] == (project["project_id"], "doc-a")
    assert captured["storage_scope"] == (project["project_id"], "doc-a")
