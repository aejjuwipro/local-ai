from fastapi import APIRouter, HTTPException

from app.core.clients import get_ollama_client, get_qdrant_client

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def readiness() -> dict[str, str]:
    try:
        get_qdrant_client().get_collections()
        get_ollama_client().list()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="A required local service is unavailable") from exc
    return {"status": "ready"}


@router.post("/documents", deprecated=True)
def legacy_document_endpoint() -> None:
    raise HTTPException(
        status_code=410,
        detail="Unscoped ingestion is disabled. Upload documents under /api/v1/projects/{project_id}.",
    )


@router.post("/documents/upload", deprecated=True)
def legacy_upload_endpoint() -> None:
    raise HTTPException(
        status_code=410,
        detail="Unscoped ingestion is disabled. Upload documents under /api/v1/projects/{project_id}.",
    )


@router.post("/chat", deprecated=True)
def legacy_chat_endpoint() -> None:
    raise HTTPException(
        status_code=410,
        detail="Unscoped chat is disabled. Use /api/v1/projects/{project_id}/chat.",
    )
