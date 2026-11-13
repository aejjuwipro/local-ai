# Local AI project conversation and decisions

**Purpose:** Maintain a project-scoped record of the decisions, implementation milestones, and operating guidance discussed for this Local AI platform. This is intended to be uploaded to the corresponding Local AI project and queried as a knowledge document.

**Record status:** Initial consolidated history, prepared 2026-11-13. This is a chronological synthesis from the conversation context available in this workspace, not a verbatim transcript. The earlier ChatGPT share URL could not be retrieved from this environment. No secrets, passwords, API keys, or environment-variable values are recorded here.

## Project context and original assessment

- The project is at `/home/an20664901/local-ai`, developed on Windows 11 through WSL2 Ubuntu.
- The intended platform uses Python virtual environments, Docker Engine in WSL, Qdrant, Open WebUI, and Ollama as the local model runtime.
- The project structure includes `agents/`, `mcp-servers/`, `knowledge/`, `projects/`, `logs/`, `data/`, Python requirements, and Docker Compose configuration. The `notes/` directory was later moved out of the project root.
- The initial request was to inspect the whole local project: directories and Python files, MCP servers, Ollama integration and tests, Python environments/dependencies, Compose/runtime assumptions, missing platform components, a proposed LangGraph/MCP/Ollama/Qdrant/FastAPI/RAG architecture, and security/configuration risks.
- The initial assessment was explicitly read-only: no file edits, deletions, renames, package installation, destructive commands, or disclosure of secrets.
- The reported root environment was `~/local-ai/.venv` with Python 3.13 and core packages including LangGraph, LangChain, LangChain Ollama, Ollama, Qdrant Client, MCP, and FastAPI. A nested `mcp-servers/.venv` used Python 3.14. The root environment was recommended as primary; nested environments were not to be removed automatically.

## Local model and service inventory supplied in chat

The user supplied output from the local Ollama API:

- Ollama reported version `0.40.15`.
- Available models included `nomic-embed-text:latest` for embeddings, `qwen3.5:4b`, `qwen3:4b`, `llama3.2:3b`, and `qwen3:8b` for completion/tool use, with model capabilities reported by Ollama.
- The intended application default chat model was `qwen3.5:4b`; the embedding model was `nomic-embed-text:latest`.
- The user asked for prioritized next steps, a detailed project state, and implementation of the next steps, with purpose-specific commits.

## Project RAG and browser workflow decisions

- The desired user workflow is to upload one document, multiple documents, a folder archive, or a ZIP describing a project, then ask project-specific questions through a browser.
- Documents must stay individually attributable and tracked. Retrieval must be scoped to the selected project and the current versions of its documents so different projects or unrelated sources are not mixed.
- Answers should be direct, cite their evidence, and abstain when the selected documents do not support an answer. A JEV-inspired evidence check was considered for separating relevant passages from passages that actually support an answer.
- The chosen stack uses FastAPI for project/document APIs, LangGraph for the project RAG workflow, LangChain Ollama embeddings, Ollama for local embedding and chat, SQLite for document/project lifecycle metadata, and Qdrant for version-tagged vectors.
- The project RAG path does not call the existing shared-workspace MCP tools: those tools read from `projects/`, which is not the same evidence boundary as project-uploaded documents. This separation avoids mixing workspace files into project-specific answers.
- MCP tools and LangChain methods used by the workflow should be documented. Current restricted MCP tools are read-only (`workspace_info`, `list_files`, `read_file`, `search_source`, `git_status`, `git_diff`, `git_log`). Project document upload and query use API/repository operations; project-document RAG reports no MCP tools used.
- Current LangChain embedding methods are `OllamaEmbeddings.embed_documents(...)` for ingestion and `OllamaEmbeddings.embed_query(...)` for retrieval. Qdrant filtering and point lifecycle use `qdrant-client` directly. LangGraph orchestrates the graph with async invocation.
- Documents can be uploaded via the authenticated Local AI API’s Swagger UI. Open WebUI is wired as an OpenAI-compatible chat interface to the project-specific API models. Open WebUI's own chat attachments/Knowledge uploads are not connected to Local AI ingestion in the implementation documented so far.
- Uploading files builds a RAG index; it does not fine-tune or train the Ollama model.
- A project overview and quickstart were requested so the module map and document upload/query workflow can be shared with other users. User-facing documentation is to be updated at each milestone.

## Documentation and delivery requirements

The user asked for the project to remain modular and extensible, with:

1. Updated project/usage documents at every milestone.
2. A purpose-specific commit at every implementation milestone, with a detailed commit message.
3. CI/CD that can later deploy or build on other machines.
4. Tests for implemented functionality and a report for each milestone.
5. Monitoring and performance reports.

The root `README.md` is intended to remain the end-user setup and usage guide. The project overview, quickstart, RAG plan, engineering roadmap, deployment guide, operations guide, and dated milestone reports provide supporting documentation.

## Engineering milestones recorded

### M1 — Modular engineering and CI quality gates

- Separated runtime and development requirements and configured Ruff/pytest.
- Added GitHub Actions checks for syntax, lint, and tests with coverage; CI uploads JUnit and coverage reports.
- Added a deterministic MCP workflow test that mocks stdio transport for unit CI.
- Milestone commit: `75676d4 feat(ci): establish Python quality gates and test reports`.

### M2 — Portable container and release delivery

- Added a non-root API Docker image and a separate deployment Compose stack with persistent data and private service networking.
- Added CI image build and semantic-tag GHCR publication workflow.
- Compose configuration validated, but building/publishing requires a permitted Docker runner and a configured GitHub remote/package permissions.
- Milestone commit: `ae25928 feat(deploy): add portable API image and GHCR release pipeline`.

### M3 — Monitoring and performance reporting

- Added authenticated Prometheus-compatible metrics with bounded labels for API request, RAG, and ingestion activity.
- Added a performance report script that measures health/readiness/model discovery and optionally project-RAG requests, emitting latency percentiles and status outcomes without recording prompts or credentials.
- A live baseline depends on the API, Ollama, Qdrant, model availability, and project documents.
- Milestone commit: `215aef8 feat(ops): add API metrics and performance reporting`.

### M4 — Reusable Jenkins CI/CD

- Added a separate Jenkins Compose deployment intended to be reused across projects: Jenkins controller, optional Python 3.13 agent, and a TLS-protected Docker-in-Docker service on a private Compose network.
- The controller has no host Docker socket. The DinD daemon has no host-published port. The DinD container is privileged and should only build trusted code.
- Added a generic `Jenkinsfile` for SCM checkout, Python syntax/lint/tests, JUnit and coverage artifacts, API image build, and semantic-tag registry publication through Jenkins credential IDs.
- Added `docs/JENKINS.md` with setup, agent registration, SCM/registry setup, reuse guidance, security boundaries, and troubleshooting.
- Local verification recorded: Compose model validation, Python compilation, agent entrypoint shell syntax, `git diff --check`, and 42 passing project tests. Ruff was not installed in the local environment and was not installed for this milestone.
- Live Jenkins, DinD, SCM checkout, and registry push were not verified from the workspace because it had no Docker socket access and no configured Git remote.
- Milestone commit: `82171a3 feat(ci): add reusable Jenkins CI/CD pipeline`.

## Current architecture and operating boundaries

- FastAPI exposes project creation, per-project document upload/list/delete, direct project chat, health/readiness, and OpenAI-compatible endpoints for Open WebUI.
- SQLite records projects and document/version metadata. Qdrant points carry project/document/version identifiers. A query filters by project and current version IDs.
- Each upload is represented as an independently tracked document/version. Re-uploading the same relative source path creates a new version for that document. The original is retained per version. The new indexed version becomes current; superseded versions are not used for current retrieval.
- The RAG workflow retrieves scoped candidates, checks evidence locally, and generates a direct answer using supported passages. When evidence is missing or fails the evidence check, the workflow abstains rather than searching another project.
- One bearer key protects the API; project-level retrieval isolation is not the same as per-user authorization. Keep the API on a trusted local network and protect `.env` and uploaded data.
- Open WebUI connects to the project's OpenAI-compatible API and selects a model corresponding to one project. Document ingestion continues through the Local AI API until Open WebUI attachment ingestion is implemented.
- Jenkins is a separate Compose project from the Qdrant/Open WebUI/application services, but it uses the same Docker Engine. It needs a repository/mirror reachable by its build agent before checkout can work.

## Maintaining this knowledge record

This file is the local source of truth for the accumulated conversation knowledge. For a future update:

1. Append a dated section describing decisions or a completed milestone. Do not add credentials, passwords, API keys, private environment values, or raw logs containing secrets.
2. Keep the same logical source path: `knowledge/local-ai-chat-history.md`.
3. Re-upload the full updated Markdown document to the same Local AI project ID using `POST /api/v1/projects/{project_id}/documents`.
4. Confirm the returned document is `indexed` and has the expected source path.

The current API does not append bytes to an indexed document in place. Re-uploading the revised complete file at the same project-relative source path creates a new version of that individual document. The new version becomes current for RAG; previous original versions remain in the version history. The uploaded document stays within the specified project and is not mixed with another project.

For future chats, the user can provide the project ID and ask to append a dated summary to this file and re-upload it. Automatic capture of all future ChatGPT conversations is not configured; the relevant conversation content must be explicitly supplied to or available to the assistant for updating the file.

## Initial conversation record

**Date:** 2026-11-13

The user asked to preserve and upload the history of this Local AI work so it can be queried as project knowledge. They also asked whether later conversation details can be added to the same knowledge document by naming the project ID. The documented approach is to append a summary here, then re-upload the full file to the same project and same relative source path so Local AI records a new version without merging it with other projects.

## API-key setup and first knowledge upload

**Date:** 2026-11-13

- The user asked how to generate `LOCAL_AI_API_KEY` for authenticated API requests. The recommended method was Python's `secrets.token_urlsafe(32)`, stored in the project `.env` without printing or sharing the value. The API must be restarted to load updated settings.
- The intended knowledge project label was `local-ai-dev-knowledge`. The API creates generated project IDs, so this label is used as a project name rather than a project ID.
- The authenticated Local AI API was reachable, but its project list was empty. A project named `local-ai-dev-knowledge` was created for this knowledge base.
- Generated project ID: `fddf06e88a3e44df961c8dcf9c3cb661`.
- `knowledge/local-ai-chat-history.md` was uploaded using source path `knowledge/local-ai-chat-history.md`. The API returned `indexed`; the document ID is `e5cc14a61c9359cfba63996e34047a0d` and the first indexed version ID is `0927b78a0e0449268e7d192f56adef3f`.
- A follow-up document-list request confirmed the source is indexed and is the project's current version. No API-key value was added to this history.

For future updates, use the same project ID above and append to this Markdown before re-uploading it at the same source path. That creates a new tracked version of this document.
