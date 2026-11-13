import json
import re
import time
from time import perf_counter
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.api.security import require_api_key
from app.observability.metrics import record_rag_run
from app.projects.repository import ProjectRepository
from app.workflows.project_rag import NO_EVIDENCE_ANSWER, invoke_project_rag

router = APIRouter(dependencies=[Depends(require_api_key)])
PROJECT_MODEL_PREFIX = "local-ai-project-"


def _repository() -> ProjectRepository:
    return ProjectRepository(get_settings().project_db_path)


def project_model_id(project: dict) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", project["name"].lower()).strip("-")[:40]
    return f"{PROJECT_MODEL_PREFIX}{slug or 'project'}-{project['project_id']}"


def _project_id_from_model(model: str) -> str | None:
    if not model.startswith(PROJECT_MODEL_PREFIX):
        return None
    suffix = model.rsplit("-", 1)[-1]
    return suffix if re.fullmatch(r"[0-9a-f]{32}", suffix) else None


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(max_length=20_000)


class ChatCompletionRequest(BaseModel):
    model: str
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)
    stream: bool = False


def _make_question(messages: list[ChatMessage]) -> tuple[str, str]:
    last_user_index = next(
        (index for index in range(len(messages) - 1, -1, -1) if messages[index].role == "user"),
        None,
    )
    if last_user_index is None:
        raise HTTPException(status_code=422, detail="At least one user message is required")

    current = messages[last_user_index].content.strip()
    if not current:
        raise HTTPException(status_code=422, detail="User message must contain text")

    history = [
        item
        for item in messages[max(0, last_user_index - 8) : last_user_index]
        if item.role != "system"
    ]
    history_text = "\n".join(f"{item.role}: {item.content}" for item in history)
    system_prompt = "\n".join(item.content for item in messages if item.role == "system")[:8_000]
    if history_text:
        question = f"Prior conversation:\n{history_text}\n\nCurrent question:\n{current}"
    else:
        question = current
    return question, system_prompt


def _completion_payload(completion_id: str, created: int, model: str, answer: str) -> dict:
    return {
        "id": completion_id,
        "object": "chat.completion",
        "created": created,
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": answer},
                "finish_reason": "stop",
            }
        ],
    }


@router.get("/models")
def list_models() -> dict:
    projects = _repository().list_projects()
    return {
        "object": "list",
        "data": [
            {
                "id": project_model_id(project),
                "object": "model",
                "created": 0,
                "owned_by": "local-ai",
                "name": project["name"],
            }
            for project in projects
        ],
    }


@router.post("/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    rag_started = perf_counter()
    question, system_prompt = _make_question(request.messages)
    project_id = _project_id_from_model(request.model)
    if project_id is None:
        raise HTTPException(
            status_code=404,
            detail="Select a project-specific model returned by GET /v1/models",
        )
    repository = _repository()
    project = repository.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="The selected project no longer exists")

    try:
        versions = repository.get_indexed_versions(project_id)
        if versions:
            result = await invoke_project_rag(
                {
                    "question": question,
                    "project_id": project_id,
                    "current_versions": versions,
                    "system_prompt": system_prompt,
                }
            )
        else:
            record_rag_run("abstained", perf_counter() - rag_started)
            result = {
                "answer": NO_EVIDENCE_ANSWER,
                "sources": [],
                "evidence": [],
                "evidence_status": "no_documents",
                "mcp_tools_used": [],
                "langchain_methods_used": [],
            }
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Project RAG request failed") from exc

    completion_id = f"chatcmpl-{uuid4().hex}"
    created = int(time.time())
    model = request.model
    answer = result["answer"]
    document_ids = sorted({item["document_id"] for item in result.get("sources", [])})
    trace = {
        "project_id": project_id,
        "project_name": project["name"],
        "sources": result.get("sources", []),
        "document_ids": document_ids,
        "evidence_ids": [item["evidence_id"] for item in result.get("evidence", [])],
        "evidence_status": result.get("evidence_status", "no_documents"),
        "mcp_tools_used": result.get("mcp_tools_used", []),
        "langchain_methods_used": result.get("langchain_methods_used", []),
    }

    if not request.stream:
        response = _completion_payload(completion_id, created, model, answer)
        response["local_ai"] = trace
        return response

    async def event_stream():
        chunks = [
            {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}],
            },
            {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": {"content": answer}, "finish_reason": None}],
            },
            {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                "local_ai": trace,
            },
        ]
        for chunk in chunks:
            yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
