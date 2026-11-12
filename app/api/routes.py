from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.core.clients import get_ollama_client, get_qdrant_client
from app.core.config import get_settings
from app.ingestion.chunking import chunk_text
from app.ingestion.loaders import MAX_UPLOAD_BYTES, extract_text
from app.retrieval.store import index_document
from app.workflows.rag import rag_graph

router = APIRouter()


class DocumentInput(BaseModel):
    source: str = Field(min_length=1, max_length=512)
    text: str = Field(min_length=1, max_length=200_000)


class QuestionInput(BaseModel):
    question: str = Field(min_length=1, max_length=20_000)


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


@router.post("/documents")
def add_document(document: DocumentInput) -> dict[str, int | str]:
    settings = get_settings()
    if len(document.text) > settings.max_document_chars:
        raise HTTPException(status_code=413, detail="Document exceeds the configured text limit")
    chunks = chunk_text(document.text, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise HTTPException(status_code=422, detail="Document text must contain non-whitespace text")
    try:
        count = index_document(document.source, chunks)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Document could not be indexed") from exc
    return {"source": document.source, "chunks_indexed": count}


@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)) -> dict[str, int | str]:
    try:
        data = await file.read(MAX_UPLOAD_BYTES + 1)
        text, source = extract_text(file.filename or "", data)
    except (UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Document could not be parsed") from exc
    finally:
        await file.close()

    settings = get_settings()
    if len(text) > settings.max_document_chars:
        raise HTTPException(status_code=413, detail="Document exceeds the configured text limit")
    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    try:
        count = index_document(source, chunks)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Document could not be indexed") from exc
    return {"source": source, "chunks_indexed": count}


@router.post("/chat")
def chat(request: QuestionInput) -> dict:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question must contain non-whitespace text")
    try:
        result = rag_graph.invoke({"question": question})
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Local RAG request failed") from exc
    return {
        "answer": result["answer"],
        "sources": result.get("sources", []),
    }
