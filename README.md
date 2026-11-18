# Local AI Project RAG

A local document question-answering platform for Windows 11 with WSL2 Ubuntu. It uses Ollama for embeddings and chat, Qdrant for vector search, FastAPI for project and document management, LangGraph to run the answer workflow, and Open WebUI as an optional browser interface.

Each project has its own model in Open WebUI. Documents are tracked separately by project, relative path, checksum, and version. Retrieval is restricted to the selected project's current document versions, and uploaded originals are retained under `data/project_documents/`.

For a module map, architecture diagram, and step-by-step view of ingestion and query workflows, see the [project overview](docs/PROJECT_OVERVIEW.md). To add files and ask questions from Open WebUI, follow the [quickstart](docs/QUICKSTART.md). The [deployment guide](docs/DEPLOYMENT.md) explains image releases and setup on another machine. The [implementation plan](docs/PROJECT_RAG_PLAN.md) records API routes, processing decisions, MCP tools, and LangChain methods. The [engineering roadmap](docs/ENGINEERING_ROADMAP.md) tracks CI/CD, testing/reporting, modularity, monitoring, and performance milestones.

For live service metrics and reproducible latency reports, see the [operations guide](docs/OPERATIONS.md).

For the separate PHP/Go/Rust customer-platform starter that runs alongside this Python Local AI service, see [templates/customer-platform](templates/customer-platform/README.md). It is an independent development scaffold and does not replace the current Local AI deployment.

For the Local-AI-first workflow, Copilot fallback criteria, capability differences, and knowledge-transfer test, see the [AI-assisted development workflow](docs/AI_DEVELOPMENT_WORKFLOW.md).

For the reusable Jenkins controller, shared build-agent setup, pipeline onboarding, and release credentials, see the [Jenkins CI/CD guide](docs/JENKINS.md). Jenkins is deployed separately from the Local AI application services.

See the [project readiness checklist](docs/PROJECT_STATUS.md) for the latest live endpoint checks, RAG status, CI/CD gaps, and end-user readiness items.

## What you need

- WSL2 Ubuntu with Python 3.13 and Docker Engine.
- Ollama reachable from WSL at `http://127.0.0.1:11434`.
- Qdrant reachable from WSL at `http://127.0.0.1:6333`.
- Optional: Open WebUI running in Docker.
- Ollama models matching the defaults in `app/core/config.py`: `qwen3.5:4b` for chat and `nomic-embed-text:latest` for embeddings. Pull them with `ollama pull qwen3.5:4b` and `ollama pull nomic-embed-text` if needed.

## Install and configure

From the repository root in WSL:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If the project environment already exists, activate it with `source .venv/bin/activate` instead of recreating it.

For contributor tools, install `requirements-dev.txt` instead; it includes the runtime requirements plus pytest, coverage, and Ruff:

```bash
pip install -r requirements-dev.txt
```

Configure the runtime through environment variables or the local `.env` file. Set `LOCAL_AI_API_KEY` to a private, locally generated value before starting the API. If Qdrant requires authentication, set `QDRANT_API_KEY` to the matching local Qdrant key. Do not commit `.env`, share the API key, or paste secrets into screenshots or support messages. Other settings and defaults are in `app/core/config.py`.

Start Qdrant using the existing local Docker setup if it is not already running:

```bash
docker compose up -d qdrant
```

Start Ollama using your WSL service or existing local setup. Confirm both services are reachable before starting the API. The API's readiness endpoint reports whether it can contact them.

## Start the API

Activate `.venv`, set `LOCAL_AI_API_KEY` in the same shell, then run:

```bash
python scripts/run_api.py
```

The runner listens on WSL loopback for local browser use and on the Docker bridge gateway for the Open WebUI container. If the container uses a different bridge gateway, set `LOCAL_AI_DOCKER_GATEWAY` to the reachable host-side gateway before launching. The default API port is `8000`; override it with `LOCAL_AI_API_PORT` if needed.

Useful URLs:

- Swagger UI: <http://localhost:8000/docs>
- Liveness: <http://localhost:8000/api/v1/health>
- Dependency readiness: <http://localhost:8000/api/v1/ready>

The health endpoints are public. Project and OpenAI-compatible routes require `Authorization: Bearer <LOCAL_AI_API_KEY>`. In Swagger UI, click **Authorize** and enter the key as a bearer token.

## Create a project and add documents

In Swagger UI:

1. Call `POST /api/v1/projects` with a project name and optional description. Save the returned `project_id`.
2. For one or more individual documents, call `POST /api/v1/projects/{project_id}/documents` and select files. Supported formats are plain text, Markdown, PDF, and DOCX.
3. For a folder, create a ZIP while preserving its relative paths, then call `POST /api/v1/projects/{project_id}/documents/archive`.
4. Call `GET /api/v1/projects/{project_id}/documents` and confirm each document has `indexed` status. The response identifies documents and versions independently.

The per-file upload limit is 10 MiB; a batch or ZIP may be up to 50 MiB and contain up to 100 supported documents. ZIP traversal paths, symbolic links, encrypted entries, duplicate normalized paths, and unsupported file types are rejected or skipped safely. Re-uploading a relative path creates a new version of that document. A failed re-index leaves its last successful version available for queries.

## Ask a question

Use `POST /api/v1/projects/{project_id}/chat` with a project-specific question:

```json
{
  "question": "What are the project's main milestones?"
}
```

You can optionally pass `document_ids` to limit a query to selected documents in that project. The response includes a direct answer, source paths, document and evidence IDs, evidence status, LangChain methods used, and MCP tools used. When the selected documents do not support an answer, the system says so instead of answering from unrelated projects or model memory.

## Connect Open WebUI

1. Keep the API running and make sure the Open WebUI container can resolve `host.docker.internal` to the WSL host. The runner's Docker bridge listener must match the container's network gateway.
2. In Open WebUI, open **Admin Settings → Connections → OpenAI API Connections** and add the base URL `http://host.docker.internal:8000/v1`.
3. Use the same `LOCAL_AI_API_KEY` as the API key for this connection, save, and refresh the model list.
4. Start a chat using the model named `local-ai-project-{project-slug}-{project-id}` for the project you want to query.

Open WebUI discovers one model per project from `GET /v1/models`. It sends chat requests to `/v1/chat/completions`; project selection in the model ID determines the retrieval scope. The `local_ai` response metadata contains source and evidence identifiers. See the [Open WebUI OpenAI-compatible connection guide](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/starting-with-openai-compatible/) for its UI details.

## How isolation and evidence work

- SQLite tracks projects, document paths, checksums, versions, status, and original-file locations.
- Qdrant stores individually identified chunks tagged with project, document, and version IDs. Queries filter by project and current version; legacy unscoped vectors are not included.
- LangChain `OllamaEmbeddings.embed_documents` creates document vectors and `embed_query` creates query vectors. The Qdrant client applies project/version filters.
- A local Ollama evidence check classifies up to three retrieved passages for direct support and likely instruction injection before answer generation. Thinking is disabled and output is bounded for local CPU use. It is a model-based safeguard, not a formal proof of correctness; verify `evidence_status` and sources in the API response.
- The existing MCP tools are read-only and scoped to the shared `projects/` workspace. Project document queries do not invoke them because that workspace is not the selected project's uploaded documents.
- Unscoped legacy document and chat API routes return `410 Gone`; use the project-scoped API routes.

The detailed design, API lifecycle, processing steps, MCP tool list, and LangChain method list are in [docs/PROJECT_RAG_PLAN.md](docs/PROJECT_RAG_PLAN.md).

## Data, security, and troubleshooting

- Project metadata is stored in `data/local_ai_projects.sqlite3`; original uploads are stored in `data/project_documents/`; Qdrant persists its own collection data. Back up these locations together if you need to preserve a working installation.
- Files under `data/` and `.env` are ignored by Git. Keep backups private because they contain document content and project metadata.
- The API uses one shared bearer key. Anyone who can use that key can access all projects; this setup does not provide per-user project permissions. Keep it on a trusted local network and do not expose the API publicly.
- If `/api/v1/ready` returns unavailable, check that Ollama and Qdrant are running and that their configured URLs are reachable from WSL.
- If Open WebUI cannot connect, check its container can resolve `host.docker.internal`, verify the Docker gateway used by `scripts/run_api.py`, and confirm the base URL ends in `/v1` and the bearer key matches.
- If Qdrant reports a vector dimension mismatch, make sure the embedding model matches `EMBEDDING_SIZE` (default 768 for `nomic-embed-text`) and use a fresh collection when changing embedding dimensions.

## Developer checks

Run the tests from the repository root:

```bash
.venv/bin/python -m pytest -q
```

CI runs syntax checks, Ruff, and tests with coverage. Each run uploads JUnit and coverage XML reports as a GitHub Actions artifact. See the [engineering roadmap](docs/ENGINEERING_ROADMAP.md) for the milestone reporting convention.

Tests that start an MCP subprocess may need to be run in an environment that permits local process communication.
