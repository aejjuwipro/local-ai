from functools import lru_cache

import ollama
from qdrant_client import QdrantClient

from app.core.config import get_settings


@lru_cache(maxsize=1)
def get_ollama_client() -> ollama.Client:
    return ollama.Client(host=get_settings().ollama_base_url)


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    settings = get_settings()
    return QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
    )
