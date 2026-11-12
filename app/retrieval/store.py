from hashlib import sha256
from typing import Any
from uuid import uuid5, NAMESPACE_URL

from qdrant_client.http import models

from app.core.clients import get_ollama_client, get_qdrant_client
from app.core.config import get_settings


def _ensure_collection() -> None:
    settings = get_settings()
    client = get_qdrant_client()
    if not client.collection_exists(settings.qdrant_collection):
        client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=models.VectorParams(
                size=settings.embedding_size,
                distance=models.Distance.COSINE,
            ),
        )


def index_document(source: str, chunks: list[str]) -> int:
    settings = get_settings()
    _ensure_collection()
    embeddings = get_ollama_client().embed(
        model=settings.ollama_embedding_model,
        input=chunks,
    )["embeddings"]
    points = []
    for index, (chunk, vector) in enumerate(zip(chunks, embeddings, strict=True)):
        digest = sha256(f"{source}\0{index}\0{chunk}".encode()).hexdigest()
        points.append(
            models.PointStruct(
                id=str(uuid5(NAMESPACE_URL, digest)),
                vector=vector,
                payload={"source": source, "chunk_index": index, "text": chunk},
            )
        )
    client = get_qdrant_client()
    # Re-ingestion replaces a source's old chunks instead of leaving stale text.
    client.delete(
        collection_name=settings.qdrant_collection,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[models.FieldCondition(key="source", match=models.MatchValue(value=source))]
            )
        ),
        wait=True,
    )
    client.upsert(
        collection_name=settings.qdrant_collection,
        points=points,
        wait=True,
    )
    return len(points)


def retrieve(query: str, limit: int | None = None) -> list[dict[str, Any]]:
    settings = get_settings()
    _ensure_collection()
    vector = get_ollama_client().embed(
        model=settings.ollama_embedding_model,
        input=query,
    )["embeddings"][0]
    result = get_qdrant_client().query_points(
        collection_name=settings.qdrant_collection,
        query=vector,
        limit=limit or settings.retrieval_limit,
        with_payload=True,
    )
    return [
        {
            "source": point.payload.get("source", "unknown"),
            "text": point.payload.get("text", ""),
            "score": point.score,
        }
        for point in result.points
    ]
