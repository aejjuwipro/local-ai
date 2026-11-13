from types import SimpleNamespace

from app.retrieval import store


class FakeQdrant:
    def __init__(self):
        self.upserts = []
        self.queries = []
        self.deletes = []

    def collection_exists(self, _name):
        return True

    def upsert(self, **kwargs):
        self.upserts.append(kwargs)

    def query_points(self, **kwargs):
        self.queries.append(kwargs)
        point = SimpleNamespace(
            payload={
                "project_id": "project-a",
                "document_id": "doc-a",
                "version_id": "version-current",
                "source": "brief.md",
                "chunk_index": 0,
                "text": "The project ships in June.",
            },
            score=0.91,
        )
        return SimpleNamespace(points=[point])

    def delete(self, **kwargs):
        self.deletes.append(kwargs)


def filter_values(filter_model):
    values = {}
    for condition in filter_model.must:
        match = condition.match
        values[condition.key] = match.any if hasattr(match, "any") else match.value
    return values


def setup_clients(monkeypatch):
    client = FakeQdrant()
    embeddings = SimpleNamespace(
        embed_documents=lambda chunks: [[0.1, 0.2] for _ in chunks],
        embed_query=lambda query: [0.3, 0.4],
    )
    settings = SimpleNamespace(
        qdrant_collection="test-collection",
        embedding_size=2,
        retrieval_limit=5,
    )
    monkeypatch.setattr(store, "get_settings", lambda: settings)
    monkeypatch.setattr(store, "get_qdrant_client", lambda: client)
    monkeypatch.setattr(store, "get_embeddings", lambda: embeddings)
    monkeypatch.setattr(store, "_ensure_collection", lambda: None)
    return client


def test_project_upsert_tags_each_chunk_with_document_and_version(monkeypatch):
    client = setup_clients(monkeypatch)

    count = store.upsert_project_version(
        "project-a",
        "doc-a",
        "version-new",
        "folder/brief.md",
        "sha256-value",
        ["first passage", "second passage"],
    )

    points = client.upserts[0]["points"]
    assert count == 2
    assert [point.payload["chunk_index"] for point in points] == [0, 1]
    assert all(point.payload["project_id"] == "project-a" for point in points)
    assert all(point.payload["document_id"] == "doc-a" for point in points)
    assert all(point.payload["version_id"] == "version-new" for point in points)
    assert all(point.payload["checksum"] == "sha256-value" for point in points)


def test_project_query_filters_by_project_and_current_versions(monkeypatch):
    client = setup_clients(monkeypatch)

    result = store.retrieve_project(
        "When does it ship?",
        "project-a",
        [{"document_id": "doc-a", "version_id": "version-current"}],
    )

    query = client.queries[0]
    values = filter_values(query["query_filter"])
    assert values == {
        "project_id": "project-a",
        "version_id": ["version-current"],
    }
    assert query["query"] == [0.3, 0.4]
    assert result[0]["source"] == "brief.md"
    assert result[0]["evidence_id"] == "doc-a:version-current:0"


def test_project_query_skips_qdrant_when_no_current_versions(monkeypatch):
    client = setup_clients(monkeypatch)

    assert store.retrieve_project("question", "project-a", []) == []
    assert client.queries == []


def test_document_deletions_filter_to_requested_project_and_version(monkeypatch):
    client = setup_clients(monkeypatch)

    store.delete_document_version("project-a", "doc-a", "version-old")
    store.delete_project_document("project-a", "doc-a")

    version_filter = filter_values(client.deletes[0]["points_selector"].filter)
    document_filter = filter_values(client.deletes[1]["points_selector"].filter)
    assert version_filter == {
        "project_id": "project-a",
        "document_id": "doc-a",
        "version_id": "version-old",
    }
    assert document_filter == {"project_id": "project-a", "document_id": "doc-a"}
