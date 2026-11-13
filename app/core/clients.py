from functools import lru_cache

import ollama
from langchain_ollama import OllamaEmbeddings
from qdrant_client import QdrantClient

from app.core.config import get_settings


@lru_cache(maxsize=1)
def get_ollama_client() -> ollama.Client:
    settings = get_settings()
    return ollama.Client(
        host=settings.ollama_base_url,
        timeout=settings.ollama_timeout_seconds,
    )


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    settings = get_settings()
    return QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
    )


@lru_cache(maxsize=1)
def get_embeddings() -> OllamaEmbeddings:
    settings = get_settings()
    return OllamaEmbeddings(
        model=settings.ollama_embedding_model,
        base_url=settings.ollama_base_url,
        dimensions=settings.embedding_size,
        sync_client_kwargs={"timeout": settings.ollama_timeout_seconds},
        async_client_kwargs={"timeout": settings.ollama_timeout_seconds},
    )
