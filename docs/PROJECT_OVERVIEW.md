# Local AI project overview

**Audience:** project owners, contributors, and people setting up or reviewing the system.  
**Current milestone:** project-scoped RAG with bounded evidence verification, CI quality gates, deployment packaging, operational metrics/reporting, reusable Jenkins CI/CD configuration, and a PHP/Go/Rust customer-platform starter.
**Last updated:** 2026-11-16.

This is the shareable map of the current implementation: what each module does, how an uploaded document becomes an answer, and where to see each step run. Setup commands and first-use instructions are also in the root [README](../README.md); the [quickstart](QUICKSTART.md) walks through adding and querying documents; design decisions and detailed processing steps are in the [project RAG plan](PROJECT_RAG_PLAN.md). The [readiness checklist](PROJECT_STATUS.md) records live endpoint results and pending work. Future modularity, CI/CD, reporting, monitoring, and performance work is tracked in the [engineering roadmap](ENGINEERING_ROADMAP.md).

The separate [customer-platform starter](../templates/customer-platform/README.md) demonstrates Laravel/PHP, Go, and Rust services with development Compose. It calls this Local AI API through a Go adapter and does not alter the current Python service.

## System at a glance

```mermaid
flowchart LR
    U[User] -->|Swagger / browser| API[FastAPI]
    U -->|OpenAI-compatible chat| WEB[Open WebUI]
    WEB -->|/v1/models and /v1/chat/completions| API

    API -->|create project, document versions| SQL[(SQLite manifest)]
    API -->|extract, chunk, store original| ING[Ingestion modules]
    ING -->|embed_documents| EMB[LangChain OllamaEmbeddings]
    EMB --> OLL[Ollama]
    ING -->|version-tagged points| Q[(Qdrant)]
    ING --> SQL

    API -->|project ID + current versions| GRAPH[Project RAG LangGraph]
    GRAPH -->|embed_query + project/version filter| RET[Scoped retrieval]
    RET --> EMB
    RET --> Q
    GRAPH -->|candidate passages| VERIFY[Evidence gate]
    VERIFY -->|structured local classification| OLL
    VERIFY -->|supported passages only| ANSWER[Direct answer generation]
    ANSWER --> OLL
    ANSWER --> API

    MCP[Restricted workspace MCP server] -. separate shared-workspace workflow .-> TOOLS[Read-only workspace tools]

    REPO[Git repository] -->|SCM checkout| AGENT[Jenkins Python 3.13 agent]
    AGENT -->|syntax, lint, tests, reports| CI[CI pipeline]
    AGENT -->|TLS Docker API| DIND[Private Docker-in-Docker]
    DIND -->|release tag push| REG[Configured container registry]
```

For project-document questions, the project ID and current document-version IDs are resolved from SQLite before retrieval. Qdrant receives both filters. The project RAG graph does not invoke the workspace MCP tools: their root is shared `projects/`, not the uploaded documents for the selected project.

## Current repository map

Generated environments and runtime data are intentionally omitted from this source map. Runtime data lives below `data/`; Python environments include the root `.venv` and older nested environments.

```text
local-ai/
├── app/
│   ├── api/                 HTTP routes, auth, OpenAI-compatible adapter
│   ├── core/                settings and cached Ollama/Qdrant/embedding clients
│   ├── ingestion/           file parsing, path validation, chunking, version ingestion
│   ├── projects/            SQLite project/document/version repository
│   ├── observability/        bounded request, RAG, and ingestion metrics
│   ├── retrieval/           Qdrant collection, point lifecycle, scoped retrieval
│   ├── workflows/           LangGraph workflows, evidence gate, MCP client workflow
│   └── main.py              FastAPI app and bearer-key middleware
├── agents/                  agent experiments and their local environment
├── docs/                    user guides, design plans, milestone reports
│   └── JENKINS.md           shared Jenkins setup and future-project onboarding
├── .github/workflows/       GitHub Actions quality and release pipelines
├── Jenkinsfile              SCM-based Jenkins quality, image build, and release pipeline
├── deploy/                  Docker Compose deployment stack for another machine
│   └── jenkins/              Reusable Jenkins controller, agent, and isolated build daemon
├── Dockerfile               non-root API image
├── mcp-servers/
│   └── restricted-dev/      read-only MCP server for the shared projects workspace
├── projects/                shared workspace exposed by the restricted MCP server
├── scripts/
│   ├── run_api.py           WSL loopback and Docker bridge API listeners
│   └── performance_report.py API latency and optional project-RAG report generator
├── monitoring/              Prometheus scrape configuration example
├── tests/                   API, repository, ingestion, workflow, and security checks
├── data/                    ignored runtime database, uploaded originals, and Qdrant files
├── docker-compose.yml       local Docker service configuration
├── requirements.txt         Python application dependencies
├── requirements-dev.txt     test, coverage, and lint dependencies
├── pyproject.toml           Ruff configuration
├── pytest.ini               test defaults
└── README.md                end-user install and usage guide
```

### Important modules

| Module | Responsibility | Used in project-document flow? |
|---|---|---|
| `app/main.py` | Creates FastAPI app, mounts routers, enforces bearer authentication | Yes |
| `app/api/projects.py` | Create/list projects, upload/list/delete documents, direct project chat | Yes |
| `app/api/openai_compat.py` | Maps Open WebUI model IDs and chat completions to a project | Yes, from Open WebUI |
| `app/api/routes.py` | Health/readiness plus retired unscoped routes returning `410 Gone` | Health only; old ingestion/chat paths are disabled |
| `app/core/config.py` | Loads models, service URLs, limits, paths, and secret settings | Yes |
| `app/core/clients.py` | Provides cached Ollama, Qdrant, and LangChain embedding clients | Yes |
| `app/ingestion/loaders.py` | Normalizes paths and extracts text from supported formats | Yes |
| `app/ingestion/chunking.py` | Splits extracted text into overlapping chunks | Yes |
| `app/ingestion/project_documents.py` | ZIP validation, immutable original storage, embedding/upsert and version lifecycle | Yes |
| `app/projects/repository.py` | SQLite manifest and current-version resolution | Yes |
| `app/observability/metrics.py` | Thread-safe low-cardinality Prometheus exposition | HTTP monitoring and RAG/ingestion instrumentation |
| `app/retrieval/store.py` | Qdrant collection, versioned points, scoped search and deletion | Yes |
| `app/workflows/project_rag.py` | LangGraph retrieve → verify → answer workflow | Yes |
| `app/workflows/evidence.py` | Local Ollama structured support/injection classification for a bounded top-three passage set | Yes |
| `app/workflows/mcp_tools.py` | MCP discovery/call loop with a read-only allowlist | No, not for uploaded-project RAG |
| `app/workflows/rag.py` | Earlier shared-workspace RAG graph that can call MCP tools | Not used by current project endpoints |
| `mcp-servers/restricted-dev/server.py` | Read-only tools rooted at the shared `projects/` workspace | Separate workspace workflow |
| `scripts/run_api.py` | Starts API listeners for local browser and Docker bridge traffic | Runtime entry point |
| `scripts/performance_report.py` | Measures API and optional project RAG latencies without writing prompts/responses to reports | Operations |
| `Dockerfile` | Builds the API runtime image as a non-root user | Deployment only; local WSL runner remains available |
| `deploy/compose.yaml` | Runs the API and Qdrant with persistent volumes on a private Docker network | Deployment only; separate from existing local Compose |
| `monitoring/prometheus.example.yml` | Authenticated Prometheus scrape target example | Operations |
| `Jenkinsfile` | Jenkins pipeline for Python checks, report archival, image build, and generic registry release | CI/CD |
| `deploy/jenkins/compose.yaml` | Separate shared Jenkins controller, optional agent, and TLS Docker-in-Docker daemon | CI/CD operations |

## See the workflow in action

### 1. Start services and the API

Follow the prerequisites and configuration in the [README](../README.md). In WSL, with the root environment active and `LOCAL_AI_API_KEY` configured, start:

```bash
python scripts/run_api.py
```

Use the public health URLs to distinguish the API process from its service dependencies:

- `http://localhost:8000/api/v1/health` checks the API process.
- `http://localhost:8000/api/v1/ready` checks Ollama and Qdrant connectivity.
- `http://localhost:8000/docs` shows the interactive FastAPI/Swagger operations.

### 2. Create and index project documents

In Swagger UI, click **Authorize** and supply the bearer key. Then:

1. Call `POST /api/v1/projects` to create a project; keep its returned `project_id`.
2. Call `POST /api/v1/projects/{project_id}/documents` to upload one or more files, or `POST /api/v1/projects/{project_id}/documents/archive` to upload a ZIP of a folder.
3. Inspect `GET /api/v1/projects/{project_id}/documents`. Each relative path has a stable document ID and separate version records, status, checksum, and chunk count.
4. Inspect the result of `POST /api/v1/projects/{project_id}/chat` to see the direct answer, document IDs, source paths, evidence IDs, evidence status, LangChain methods, and MCP tools used.

The full endpoint list and upload limits are in the [plan](PROJECT_RAG_PLAN.md#api-lifecycle) and [README](../README.md#create-a-project-and-add-documents).

### 3. Follow one upload through the code

`POST /documents` or ZIP upload → `app/api/projects.py` → path validation and extraction in `app/ingestion/loaders.py` → document/version row in `app/projects/repository.py` → original file retained below `data/project_documents/{project_id}/{document_id}/{version_id}/` → chunking → `OllamaEmbeddings.embed_documents` → version-tagged Qdrant points in `app/retrieval/store.py` → SQLite marks that version current.

### 4. Follow one question through the code

Swagger project chat or Open WebUI → `app/api/projects.py` or `app/api/openai_compat.py` → SQLite selects allowed current versions → `project_rag_graph.ainvoke(...)` → graph retrieval node calls `OllamaEmbeddings.embed_query` and Qdrant with project/version filters → evidence node classifies passages through Ollama → answer node generates a direct answer from retained passages → API returns cited sources and evidence IDs.

Open WebUI connects to `http://host.docker.internal:8000/v1` and receives one selectable model per project in the local WSL setup. The [deployment guide](DEPLOYMENT.md) covers the shared Docker network and image release workflow for another machine.

## Tooling in this implementation

### LangGraph

LangGraph is used directly in both workflow modules. The current project graph is a three-node `StateGraph` in `app/workflows/project_rag.py`: `retrieve`, `verify_evidence`, and `answer`. The API invokes its compiled graph asynchronously with `.ainvoke(...)`. The earlier shared-workspace graph in `app/workflows/rag.py` is separate and is not called by the current project endpoints.

### LangChain

`langchain-ollama` supplies `OllamaEmbeddings.embed_documents(...)` during ingestion and `OllamaEmbeddings.embed_query(...)` during project retrieval. Qdrant point creation, filtering, and deletion use `qdrant-client` directly; a LangChain Qdrant vector-store adapter is not used.

### MCP

The restricted server exposes these read-only tools: `workspace_info`, `list_files`, `read_file`, `search_source`, `git_status`, `git_diff`, and `git_log`. The MCP client workflow in `app/workflows/mcp_tools.py` discovers those tools, applies an allowlist, caps calls/output, and passes them to Ollama's native tool-call interface. It is not currently a LangChain tool adapter. These MCP tools are kept out of project-document queries to preserve project isolation.

### Jenkins CI/CD

The reusable controller stack is in `deploy/jenkins/`, separate from the Local AI runtime. It schedules repository `Jenkinsfile` jobs only on a `python-3.13-docker` agent; image builds use a TLS-protected Docker-in-Docker service on a private network. The setup guide covers onboarding and shared use by future repositories. Jenkins CI has no MCP calls and makes no changes to the LangGraph/LangChain request workflow.

## Data boundaries and limitations

- SQLite stores project metadata, document records, version history, and each original's relative storage path.
- Uploaded originals live under `data/project_documents/`; Qdrant stores versioned chunks; the configured collection defaults to `local_knowledge`.
- Project queries filter on project ID and current version IDs. Legacy unscoped vectors are not migrated into these project queries.
- One bearer key protects all projects; project IDs provide retrieval isolation, not per-user authorization.
- The evidence check is a local model classification step, not a formal proof. Inspect citations and original files for consequential decisions.
- The project-document path intentionally uses no MCP tools. The separate shared-workspace tools are not evidence from uploaded project files.

## Milestone log and update rule

This overview is the maintained, shareable snapshot of the implemented architecture. Update its repository map, workflow diagram, module descriptions, setup links, limitations, and milestone log in the same change whenever a milestone adds or changes a user-visible workflow, module boundary, runtime service, security boundary, or integration. Update the README and detailed plan links if their setup steps or endpoint behavior change.

| Date | Milestone |
|---|---|
| 2026-11-13 | Added project-isolated document ingestion, immutable per-version originals, scoped Qdrant retrieval, evidence-gated project answers, and project-specific Open WebUI models. |
| 2026-11-13 | Restored the README as an end-user setup and usage guide. |
| 2026-11-13 | Added this shareable module map and in-action workflow walkthrough. |
| 2026-11-13 | Added a step-by-step quickstart for project creation, document/ZIP ingestion, and Open WebUI querying. Documented that Open WebUI chat uploads are not yet connected to the ingestion API and that this is RAG indexing, not model fine-tuning. |
| 2026-11-13 | Added runtime/development dependency separation, deterministic MCP workflow unit coverage, and GitHub Actions CI with syntax/lint/test/coverage reports. Local results are in the [M1 report](reports/2026-11-13-m1-engineering-quality.md). |
| 2026-11-13 | Added a non-root API image, isolated deployment Compose stack, CI image build, and semantic-tag GHCR publishing workflow. Compose config validates locally; image build and GHCR publication await Docker runner access and a GitHub remote. See the [deployment guide](DEPLOYMENT.md) and [M2 report](reports/2026-11-13-m2-container-delivery.md). |
| 2026-11-13 | Added authenticated Prometheus metrics, a privacy-conscious API/RAG latency report generator, unit coverage, and operations instructions. See the [M3 report](reports/2026-11-13-m3-operations.md). |
| 2026-11-13 | Added a separate reusable Jenkins controller/agent stack, isolated TLS build daemon, generic SCM pipeline, report archival, and release-tag registry publishing. See the [Jenkins guide](JENKINS.md) and [M4 report](reports/2026-11-13-m4-jenkins.md). |
| 2026-11-13 | Reduced CPU-only Ollama evidence-verification timeouts with compact passage indexes, bounded no-thinking classification/answer generation, and live checks for direct, non-streaming, and streaming chat. All three pass on port 8000. See the [M5 report](reports/2026-11-13-m5-rag-reliability.md). |
| 2026-11-16 | Added a separate Laravel/PHP + Go + Rust customer-platform development scaffold, Compose services, Local AI adapter, Rust patch-path validation endpoint, service tests, and setup/security guide. See the [M7 report](reports/2026-11-16-m7-customer-platform-template.md). |
