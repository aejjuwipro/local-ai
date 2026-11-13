# Local AI quickstart

This guide walks through adding documents to a project and asking questions from Open WebUI.

> **Important:** Uploading documents to this utility adds them to a project's RAG knowledge base. It does not train or fine-tune the Ollama model. The original files and indexed chunks are stored locally so answers can retrieve relevant passages and cite their sources.
>
> **Current upload path:** Open WebUI is connected as a chat interface, but its chat attachment/Knowledge upload is not wired to this project's ingestion API. Upload documents through the Local AI API's Swagger page in your browser, then query the resulting project model in Open WebUI.

## 1. Start the local services

In WSL, make sure Ollama and Qdrant are running. Qdrant can be started from the project root with the existing Compose configuration if it is not already running:

```bash
docker compose up -d qdrant
```

Ollama must have the configured chat and embedding models available. The defaults are `qwen3.5:4b` and `nomic-embed-text:latest`; see `app/core/config.py` if your model names differ.

## 2. Start the Local AI API

In a WSL terminal from `~/local-ai`:

```bash
source .venv/bin/activate
python scripts/run_api.py
```

Set `LOCAL_AI_API_KEY` through your local `.env` or the shell before launching. If Open WebUI runs in Docker on a non-default bridge, set `LOCAL_AI_DOCKER_GATEWAY` to the Docker host gateway that the container can reach. The default API port is `8000`; `LOCAL_AI_API_PORT` changes it.

Keep this terminal running. In another browser tab, check:

- API process: <http://localhost:8000/api/v1/health>
- Ollama and Qdrant connectivity: <http://localhost:8000/api/v1/ready>
- Interactive API page: <http://localhost:8000/docs>

Readiness should return `{"status":"ready"}` before indexing files.

## 3. Create a project

Open <http://localhost:8000/docs>. Click **Authorize**, enter the configured API key as the bearer token, and authorize. Then open `POST /api/v1/projects`, click **Try it out**, and submit a project name, for example:

```json
{
  "name": "Apollo",
  "description": "Project plans and design documents"
}
```

Click **Execute** and copy the returned `project_id`. The project is the isolation boundary: documents in another project are not searched when you ask questions using this project.

## 4. Upload one or more documents

In Swagger UI, open `POST /api/v1/projects/{project_id}/documents`, click **Try it out**, enter the project ID, and select one or more files. Supported file types are `.txt`, `.md`, `.pdf`, and `.docx`.

Limits are 10 MiB per document, 50 MiB total per batch, and 100 files per batch. The response reports indexing status for each file. A failed file is reported separately; it does not combine its content with another document.

## 5. Upload a folder as a ZIP

Create a ZIP of the folder while preserving its relative paths. For example, the archive can contain:

```text
requirements/overview.md
requirements/security.pdf
planning/roadmap.docx
```

In Swagger UI, use `POST /api/v1/projects/{project_id}/documents/archive`, enter the project ID, select the `.zip` file, and execute. Each supported file inside the archive becomes an independently tracked document. Folder-relative paths are retained as source names. Unsupported archive entries are listed as skipped.

ZIP uploads are limited to 50 MiB and 100 supported documents. Unsafe paths, symbolic links, encrypted entries, and duplicate normalized paths are rejected.

## 6. Verify document status and versions

Call `GET /api/v1/projects/{project_id}/documents`. Confirm the expected paths show `indexed`. The records expose document IDs, current version IDs, checksums, sizes, and chunk counts. A re-upload of the same relative path creates a new version; the previously indexed version stays active if the new upload fails.

Original files are retained separately below:

```text
data/project_documents/{project_id}/{document_id}/{version_id}/...
```

The SQLite manifest is `data/local_ai_projects.sqlite3`; Qdrant holds the indexed vectors. Back up these data stores if you need to preserve a project.

## 7. Connect and use Open WebUI

In Open WebUI, open **Admin Settings → Connections → OpenAI API Connections** and add:

- **Base URL:** `http://host.docker.internal:8000/v1`
- **API key:** the same local `LOCAL_AI_API_KEY` used by the API

Save and refresh the model list. Choose `local-ai-project-{project-slug}-{project-id}` for the project you created. Ask a question in a new chat. The API restricts retrieval to that project's current indexed document versions and returns source/evidence identifiers in its Local AI response metadata.

Open WebUI's own chat attachment or Knowledge upload does not currently add files to this Local AI project. Use Swagger UI in the browser for ingestion. Then use Open WebUI for questions.

## 8. Ask directly through Swagger instead

For a browser-only workflow without Open WebUI, call `POST /api/v1/projects/{project_id}/chat` in Swagger. The request can include a list of document IDs if you want to restrict a query to selected documents:

```json
{
  "question": "What are the committed project milestones?",
  "document_ids": ["<document-id>"]
}
```

Leave out `document_ids` to search all currently indexed documents in that project. If the selected documents don't support an answer, the service abstains instead of searching other projects.

## 9. Update or remove documents

- **Add a new source path:** upload it to the project's documents endpoint.
- **Update a document:** re-upload the same relative path. The new content gets a new version and becomes current after successful indexing.
- **Review status:** call `GET /api/v1/projects/{project_id}/documents`.
- **Delete one document:** call `DELETE /api/v1/projects/{project_id}/documents/{document_id}`. This removes that document's project vectors, metadata, and retained originals.

## Troubleshooting

| Symptom | Check |
|---|---|
| Readiness is unavailable | Confirm Ollama and Qdrant are running and their URLs in `app/core/config.py` or `.env` are reachable from WSL. |
| Swagger returns unauthorized | Use **Authorize** and provide the same bearer key configured as `LOCAL_AI_API_KEY`. |
| Open WebUI cannot connect | Check API process, Docker host gateway, `host.docker.internal`, `/v1` suffix, and API key. |
| Project model is not listed | Create a project, refresh Open WebUI's model list, and check `GET /v1/models` in Swagger/HTTP client with bearer authentication. |
| Upload reports failed | Check file type/size and per-file status; verify Ollama embeddings and Qdrant readiness. |
| Answer says evidence is insufficient | Check indexed status, ask a question covered by the selected files, or limit/select the intended documents. |
| Chat returns `verification_failed` or no sources | Restart the API after updating the code, confirm Ollama is reachable, and inspect `evidence_status`. A 200 response can be a safe abstention rather than a grounded answer. |

## Related project guides

- [End-user setup and project guide](../README.md)
- [Architecture and module walkthrough](PROJECT_OVERVIEW.md)
- [Detailed design and implementation plan](PROJECT_RAG_PLAN.md)
- [Deployment to another machine](DEPLOYMENT.md)
- [Reusable Jenkins CI/CD setup](JENKINS.md)
- [Monitoring and performance reports](OPERATIONS.md)
