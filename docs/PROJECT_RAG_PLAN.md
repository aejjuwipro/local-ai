# Project-scoped document RAG: plan and implementation record

## Goal

Allow a user to create a project, add one document, multiple documents, or a ZIP of a folder, then ask project-specific questions. Every document and indexed chunk must remain attributable to one project and one document version. A query must never retrieve unscoped legacy content or content from another project.

Answers should be concise, cite the exact project document(s), and say when the selected documents do not contain enough evidence. The upload/query API is the supported workflow; the Open WebUI model selector will expose one model per project.

For the current repository map, module responsibilities, and a walkthrough of the workflow in action, see [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md). For hands-on setup and upload instructions, see the [quickstart](QUICKSTART.md). Update the overview and quickstart in the same change as milestones that change user-facing behavior, architecture, integrations, or security boundaries.

## Design decisions

1. **SQLite tracks project and document lifecycle.** Project IDs, document IDs, source paths, content hashes, version IDs, indexing state, chunk counts, original-file storage paths, and timestamps are stored locally. SQLite is in the Python standard library; no database dependency is added. Original uploads are retained independently below `data/project_documents/{project_id}/{document_id}/{version_id}/...`; re-uploads preserve prior version files.
2. **Qdrant stores versioned chunks.** Every point carries `project_id`, `document_id`, `version_id`, `source`, `checksum`, and `chunk_index`. New points are written before the current version changes. Queries filter by project and current document version IDs. Old-version cleanup happens after the metadata switch; stale points are therefore excluded even if cleanup fails.
3. **Documents are independent records.** A source path is unique within its project. Re-uploading the same path creates a new version of that document. Different documents with matching filenames in different folders remain separate through their relative paths and stable document IDs.
4. **Folder upload uses ZIP.** ZIP paths are normalized and checked for traversal, symlinks, unsupported files, file-count limits, per-file limits, and total expanded size. Multi-file upload is also supported directly.
5. **Project scope is mandatory.** Project chat and project-specific OpenAI-compatible models always pass a project filter to Qdrant. Existing points without project/version metadata are treated as legacy and are never included in project queries. No existing Qdrant points are migrated or deleted as part of this enhancement.
6. **Jev-inspired evidence gate, local only.** “JEV” is not defined in the repository. This plan uses the Jev RAG concept of separating topical relevance from answer evidence: after scoped retrieval, a local Ollama check identifies passages that support the question and flags likely instruction-injection text. Only retained passages reach answer generation. No external Jev/TypeSafe service or API key is introduced. If evidence is absent or the local check fails, the answer abstains and returns the retrieved source trace.

## API lifecycle

| Operation | Route | Effect |
|---|---|---|
| Create/list projects | `POST/GET /api/v1/projects` | Create a project ID and list project records |
| Upload one/many docs | `POST /api/v1/projects/{project_id}/documents` | Parse, version, embed, and index each file independently |
| Upload a folder archive | `POST /api/v1/projects/{project_id}/documents/archive` | Safely extract supported files and process each as an individual document |
| List project docs | `GET /api/v1/projects/{project_id}/documents` | Return source, document/version IDs, checksum, status, and counts |
| Delete one document | `DELETE /api/v1/projects/{project_id}/documents/{document_id}` | Delete only that document’s points and metadata |
| Ask within a project | `POST /api/v1/projects/{project_id}/chat` | Retrieve only current versions in that project; optionally restrict to selected document IDs |
| Open WebUI model list | `GET /v1/models` | Return one selectable model per project |
| Open WebUI chat | `POST /v1/chat/completions` | Resolve the selected model to its project ID, then run the same scoped workflow |

The previous unscoped document and chat routes will be deprecated with `410 Gone`; this prevents an accidental fallback to cross-project retrieval. Existing document points are left untouched and must be explicitly re-ingested into a project if they are to be used.

## Operator setup: first project and Open WebUI

1. Start Qdrant and Ollama using the existing services, then set `LOCAL_AI_API_KEY` in the shell used to launch the API. Start `scripts/run_api.py` with the root `.venv` Python. The API listens on WSL loopback for Swagger/browser use and the Docker bridge gateway for the existing Open WebUI container. It requires `LOCAL_AI_DOCKER_GATEWAY` to match the host-side gateway that the container can reach if Docker uses a different bridge.
2. Open `http://localhost:8000/docs`, authorize with the bearer key, create a project, then upload files through the project documents endpoint. For a folder, ZIP it while keeping the folder-relative paths and use the archive endpoint. Check document status and versions in the project document listing before querying.
3. In Open WebUI Admin → Settings → Connections → OpenAI API Connections, add `http://host.docker.internal:8000/v1` as the base URL and use the same API key as the bearer token. Save and refresh available models. Open WebUI will show `local-ai-project-{project-slug}-{project-id}` for each created project.
4. Start a chat with that project's model. Responses are grounded only in that project's current document versions. Use API `local_ai` response metadata or the direct project chat endpoint for document/evidence IDs; ordinary chat text remains concise.

Open WebUI settings are intentionally not changed automatically by this implementation. The API key should be a locally generated secret and must not be included in screenshots, shell transcripts, or source control. Open WebUI's documented OpenAI-compatible connection flow and Docker host URL are described in its [provider connection guide](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/starting-with-openai-compatible/) and [Docker quick start](https://docs.openwebui.com/getting-started/quick-start/).

## Per-upload processing

1. Validate project and file/archive limits.
2. Normalize a relative source path; reject traversal and unsupported formats.
3. Extract text and calculate a SHA-256 checksum.
4. Create or find the document record and insert an `indexing` version record.
5. Atomically save the original bytes under a project/document/version-specific path.
6. Chunk the text, call LangChain `OllamaEmbeddings.embed_documents`, and upsert version-tagged points to Qdrant.
7. In one SQLite transaction, mark the new version current/indexed and the previous version superseded.
8. Delete the superseded version’s Qdrant points. If cleanup fails, queries still exclude it using the current version ID; prior original files remain available as version history.
9. On failure, retain the previous indexed version, remove the failed attempt's stored bytes when possible, and mark only the attempted version failed with a safe error message.

## Per-query processing

1. Resolve and validate the project; resolve any selected document IDs against that project.
2. Build the allowed current-version ID set from SQLite.
3. Call LangChain `OllamaEmbeddings.embed_query`, then Qdrant `query_points` with mandatory project and version filters.
4. Run the local evidence gate on the top three complete candidates by default. The model returns compact integer passage indexes rather than repeating long evidence IDs; the service maps only valid indexes back to the stable document/version/chunk IDs. Thinking is disabled and verifier output is capped. Untrusted document text is treated as data.
5. If evidence remains, use the local chat model. If no evidence remains, abstain instead of answering from other projects or unsupported model knowledge. Do not expose the current shared-workspace MCP tools to project document queries because their root is not project-specific.
6. Return the direct answer, citations, project ID, document IDs, evidence IDs, LangChain methods used, and MCP tools actually used. Do not return hidden chain-of-thought.

## Tools and methods in this project

### MCP allowlist available to the answer model

These are the existing restricted development server tools. They are read-only and scoped to `~/local-ai/projects`. Project-document RAG does not invoke them because this shared filesystem root is not the uploaded document's project scope; invoking them could mix evidence across projects.

| MCP tool | Purpose |
|---|---|
| `workspace_info` | Report the configured restricted workspace |
| `list_files` | List names below the restricted workspace |
| `read_file` | Read an allowlisted source/text file |
| `search_source` | Search allowlisted source/text files; rejects outside-workspace symlinks |
| `git_status` | Read Git status |
| `git_diff` | Read the unstaged diff |
| `git_log` | Read a bounded recent commit list |

Project document upload, listing, deletion, and filtering are API/repository operations, not MCP tools. No write/shell MCP tool is added.

### LangChain methods

| Method | Use |
|---|---|
| `OllamaEmbeddings.embed_documents(texts)` | Embed each document’s chunks during ingestion |
| `OllamaEmbeddings.embed_query(query)` | Embed a project-scoped user query |

`langchain-qdrant` is not installed in the current root environment, so scoped Qdrant filtering and point lifecycle continue to use `qdrant-client` directly. No LangChain vector-store method is claimed or called. LangGraph `.ainvoke(...)` orchestrates the project query. Ollama’s chat API performs evidence assessment and answer generation. `mcp_tools_used` is empty for document RAG queries.

## Tests to add/run

- SQLite project/document/version lifecycle and per-project uniqueness.
- ZIP traversal, symlink, unsupported type, and size-limit rejection.
- Version replacement order and failed-reindex preservation.
- Qdrant query filters always include project and current version IDs, including optional document selection.
- Evidence gate retains supporting passages, drops irrelevant/injection candidates, and abstains on failure/empty evidence.
- OpenAI model IDs map to exactly one project; project chat output returns only that project’s sources.
- Existing MCP allowlist and API bearer authentication remain intact.

## Source note on Jev

The Jev RAG guide describes retrieving candidates, judging relevance, retaining passages in code, and generating with sources; it also warns that relevance alone is not factual support. This implementation adopts that separation locally rather than adding an external Jev dependency: [Jev RAG evidence filtering](https://jev101.com/en/guide/rag-reranking.html). The local verifier asks Ollama for structured support/injection labels; it is not the Jev product and not a formal guarantee of correctness.

## Implementation record

- Added a SQLite project/document/version manifest, immutable original-file retention per version, and versioned Qdrant payloads with mandatory `project_id` and current `version_id` filters.
- Added multi-file upload and safe ZIP folder upload, per-document history/listing, and isolated document deletion.
- Added project-scoped chat plus per-project OpenAI-compatible model IDs for Open WebUI.
- Added a local Ollama evidence-classification stage before answer generation; unsupported or unverifiable evidence causes abstention.
- Added temporary-DB, mocked-vector-store, upload-safety, evidence-gate, and project-model tests. Existing unscoped Qdrant points are not migrated or deleted.
