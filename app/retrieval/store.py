from typing import Any
from uuid import NAMESPACE_URL, uuid5

from qdrant_client.http import models

from app.core.clients import get_embeddings, get_qdrant_client
from app.core.config import get_settings


def _ensure_collection() -> None:
    settings = get_settings()
    client = get_qdrant_client()
    if not client.collection_exists(settings.qdrant_collection):
        try:
            client.create_collection(
                collection_name=settings.qdrant_collection,
                vectors_config=models.VectorParams(
                    size=settings.embedding_size,
                    distance=models.Distance.COSINE,
                ),
            )
        except Exception:
            if not client.collection_exists(settings.qdrant_collection):
                raise


def upsert_project_version(
    project_id: str,
    document_id: str,
    version_id: str,
    source: str,
    checksum: str,
    chunks: list[str],
) -> int:
    settings = get_settings()
    _ensure_collection()
    embeddings = get_embeddings().embed_documents(chunks)
    points = []
    for index, (chunk, vector) in enumerate(zip(chunks, embeddings, strict=True)):
        point_id = uuid5(NAMESPACE_URL, f"{document_id}:{version_id}:{index}")
        points.append(
            models.PointStruct(
                id=str(point_id),
                vector=vector,
                payload={
                    "project_id": project_id,
                    "document_id": document_id,
                    "version_id": version_id,
                    "source": source,
                    "checksum": checksum,
                    "chunk_index": index,
                    "text": chunk,
                },
            )
        )
    get_qdrant_client().upsert(
        collection_name=settings.qdrant_collection,
        points=points,
        wait=True,
    )
    return len(points)


def delete_document_version(project_id: str, document_id: str, version_id: str) -> None:
    settings = get_settings()
    client = get_qdrant_client()
    if not client.collection_exists(settings.qdrant_collection):
        return
    client.delete(
        collection_name=settings.qdrant_collection,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(key="project_id", match=models.MatchValue(value=project_id)),
                    models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id)),
                    models.FieldCondition(key="version_id", match=models.MatchValue(value=version_id)),
                ]
            )
        ),
        wait=True,
    )


def delete_project_document(project_id: str, document_id: str) -> None:
    settings = get_settings()
    client = get_qdrant_client()
    if not client.collection_exists(settings.qdrant_collection):
        return
    client.delete(
        collection_name=settings.qdrant_collection,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(key="project_id", match=models.MatchValue(value=project_id)),
                    models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id)),
                ]
            )
        ),
        wait=True,
    )


def retrieve_project(
    query: str,
    project_id: str,
    current_versions: list[dict[str, str]],
    limit: int | None = None,
) -> list[dict[str, Any]]:
    if not current_versions:
        return []
    settings = get_settings()
    _ensure_collection()
    vector = get_embeddings().embed_query(query)
    version_ids = [item["version_id"] for item in current_versions]
    query_filter = models.Filter(
        must=[
            models.FieldCondition(key="project_id", match=models.MatchValue(value=project_id)),
            models.FieldCondition(key="version_id", match=models.MatchAny(any=version_ids)),
        ]
    )
    result = get_qdrant_client().query_points(
        collection_name=settings.qdrant_collection,
        query=vector,
        limit=limit or settings.retrieval_limit,
        with_payload=True,
        query_filter=query_filter,
    )
    return [
        {
            "source": point.payload.get("source", "unknown"),
            "text": point.payload.get("text", ""),
            "project_id": point.payload.get("project_id"),
            "document_id": point.payload.get("document_id"),
            "version_id": point.payload.get("version_id"),
            "chunk_index": point.payload.get("chunk_index"),
            "evidence_id": (
                f"{point.payload.get('document_id')}:{point.payload.get('version_id')}:{point.payload.get('chunk_index')}"
            ),
            "score": point.score,
        }
        for point in result.points
    ]
