from pathlib import PurePosixPath
from time import perf_counter

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.api.security import require_api_key
from app.ingestion.loaders import MAX_UPLOAD_BYTES, extract_text, normalize_source_path
from app.ingestion.project_documents import (
    MAX_ARCHIVE_BYTES,
    MAX_BATCH_BYTES,
    delete_stored_versions,
    ingest_project_document,
    unpack_document_archive,
)
from app.observability.metrics import record_document_ingestion, record_rag_run
from app.projects.repository import ProjectRepository
from app.retrieval.store import delete_project_document
from app.workflows.project_rag import NO_EVIDENCE_ANSWER, invoke_project_rag

router = APIRouter(dependencies=[Depends(require_api_key)])


class ProjectInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2_000)


class ProjectQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=20_000)
    document_ids: list[str] | None = Field(default=None, max_length=100)


def get_project_repository() -> ProjectRepository:
    return ProjectRepository(get_settings().project_db_path)


def _require_project(repository: ProjectRepository, project_id: str) -> dict:
    project = repository.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project does not exist")
    return project


def _record_failed_document(
    repository: ProjectRepository,
    project_id: str,
    source: str,
    data: bytes,
    error: str,
) -> dict:
    import hashlib

    document_id, version_id, _previous = repository.begin_document_version(
        project_id,
        source,
        hashlib.sha256(data).hexdigest(),
        len(data),
    )
    repository.fail_document_version(document_id, version_id, error)
    return {
        "document_id": document_id,
        "version_id": version_id,
        "source": source,
        "status": "failed",
        "error": error,
    }


async def _index_uploads(
    project_id: str,
    uploads: list[tuple[str, bytes]],
    repository: ProjectRepository,
) -> list[dict]:
    results = []
    seen: set[str] = set()
    total_bytes = sum(len(data) for _name, data in uploads)
    if total_bytes > MAX_BATCH_BYTES:
        raise HTTPException(status_code=413, detail="Combined uploads exceed the 50 MiB batch limit")
    if len(uploads) > 100:
        raise HTTPException(status_code=413, detail="A batch may contain at most 100 files")

    for filename, data in uploads:
        try:
            source = normalize_source_path(filename, preserve_path=True)
        except ValueError:
            results.append({"source": "invalid-path", "status": "failed", "error": "invalid_path"})
            record_document_ingestion("failed")
            continue
        if source in seen:
            results.append({"source": source, "status": "failed", "error": "duplicate_path"})
            record_document_ingestion("failed")
            continue
        seen.add(source)

        try:
            if len(data) > MAX_UPLOAD_BYTES:
                raise ValueError("Document exceeds the 10 MiB per-file limit")
            text, _safe_source = extract_text(source, data, preserve_path=True)
        except Exception as exc:
            try:
                failed = _record_failed_document(
                    repository,
                    project_id,
                    source,
                    data,
                    type(exc).__name__,
                )
                results.append(failed)
                record_document_ingestion("failed")
            except Exception:
                results.append({"source": source, "status": "failed", "error": type(exc).__name__})
                record_document_ingestion("failed")
            continue

        try:
            result = await run_in_threadpool(
                ingest_project_document,
                repository,
                project_id,
                source,
                data,
                text,
            )
            results.append(result)
            record_document_ingestion(result.get("status", "failed"))
        except Exception as exc:
            results.append({"source": source, "status": "failed", "error": type(exc).__name__})
            record_document_ingestion("failed")
    return results


@router.post("/projects")
def create_project(project: ProjectInput) -> dict:
    return get_project_repository().create_project(
        project.name.strip(),
        project.description.strip(),
    )


@router.get("/projects")
def list_projects() -> list[dict]:
    return get_project_repository().list_projects()


@router.post("/projects/{project_id}/documents")
async def upload_project_documents(
    project_id: str,
    files: list[UploadFile] = File(...),
) -> dict:
    repository = get_project_repository()
    _require_project(repository, project_id)
    if len(files) > 100:
        raise HTTPException(status_code=413, detail="A batch may contain at most 100 files")

    uploads: list[tuple[str, bytes]] = []
    total = 0
    for index, upload in enumerate(files):
        try:
            read_limit = min(MAX_UPLOAD_BYTES + 1, MAX_BATCH_BYTES - total + 1)
            data = await upload.read(read_limit)
        finally:
            await upload.close()
        total += len(data)
        if total > MAX_BATCH_BYTES:
            for remaining in files[index + 1 :]:
                await remaining.close()
            raise HTTPException(status_code=413, detail="Combined uploads exceed the 50 MiB batch limit")
        uploads.append((upload.filename or "", data))

    results = await _index_uploads(project_id, uploads, repository)
    return {
        "project_id": project_id,
        "documents": results,
        "indexed_count": sum(item["status"] == "indexed" for item in results),
        "failed_count": sum(item["status"] == "failed" for item in results),
    }


@router.post("/projects/{project_id}/documents/archive")
async def upload_project_archive(project_id: str, file: UploadFile = File(...)) -> dict:
    repository = get_project_repository()
    _require_project(repository, project_id)
    if PurePosixPath(file.filename or "").suffix.lower() != ".zip":
        raise HTTPException(status_code=422, detail="Upload a .zip archive for folder ingestion")
    archive_data = await file.read(MAX_ARCHIVE_BYTES + 1)
    await file.close()
    try:
        uploads, skipped = unpack_document_archive(archive_data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    results = await _index_uploads(project_id, uploads, repository)
    return {
        "project_id": project_id,
        "documents": results,
        "indexed_count": sum(item["status"] == "indexed" for item in results),
        "failed_count": sum(item["status"] == "failed" for item in results),
        "skipped_files": skipped,
    }


@router.get("/projects/{project_id}/documents")
def list_project_documents(project_id: str) -> list[dict]:
    repository = get_project_repository()
    _require_project(repository, project_id)
    return repository.list_documents(project_id)


@router.delete("/projects/{project_id}/documents/{document_id}")
def delete_project_document_route(project_id: str, document_id: str) -> dict[str, str]:
    repository = get_project_repository()
    _require_project(repository, project_id)
    if repository.get_document(project_id, document_id) is None:
        raise HTTPException(status_code=404, detail="Document does not exist in this project")
    storage_paths = repository.get_document_storage_paths(project_id, document_id)
    try:
        delete_project_document(project_id, document_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Document vectors could not be deleted") from exc
    repository.delete_document_record(project_id, document_id)
    try:
        delete_stored_versions(storage_paths)
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=500, detail="Document metadata and vectors were deleted, but stored files need cleanup") from exc
    return {"status": "deleted", "document_id": document_id}


@router.post("/projects/{project_id}/chat")
async def chat_within_project(project_id: str, request: ProjectQuestion) -> dict:
    rag_started = perf_counter()
    repository = get_project_repository()
    project = _require_project(repository, project_id)
    try:
        versions = repository.get_indexed_versions(project_id, request.document_ids)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question must contain non-whitespace text")

    if not versions:
        record_rag_run("abstained", perf_counter() - rag_started)
        result = {
            "answer": NO_EVIDENCE_ANSWER,
            "sources": [],
            "evidence": [],
            "evidence_status": "no_documents",
            "mcp_tools_used": [],
            "langchain_methods_used": [],
        }
    else:
        try:
            result = await invoke_project_rag(
                {
                    "question": question,
                    "project_id": project_id,
                    "current_versions": versions,
                }
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail="Project RAG request failed") from exc

    return {
        "project_id": project_id,
        "project_name": project["name"],
        "answer": result["answer"],
        "sources": result.get("sources", []),
        "document_ids": sorted({item["document_id"] for item in result.get("sources", [])}),
        "evidence_ids": [item["evidence_id"] for item in result.get("evidence", [])],
        "evidence_status": result.get("evidence_status", "no_documents"),
        "mcp_tools_used": result.get("mcp_tools_used", []),
        "langchain_methods_used": result.get("langchain_methods_used", []),
    }
