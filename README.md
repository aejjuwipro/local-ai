# Local AI

## Runtime

Use the root Python 3.13 environment as the primary application environment. Ollama and Qdrant should be reachable at `127.0.0.1:11434` and `127.0.0.1:6333` from the WSL process. Runtime settings can be overridden with environment variables; `QDRANT_API_KEY` is read from the local environment or `.env` and is never returned by the API.

Start the API from the repository root:

```bash
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The API binds to loopback by default in this command. Keep that binding unless a deliberate access-control and network plan is in place.

## API

- `GET /api/v1/health` — process liveness.
- `GET /api/v1/ready` — checks Ollama and Qdrant connectivity.
- `POST /api/v1/documents` — index plain text with a citation label. Re-ingesting a source replaces its prior chunks.
- `POST /api/v1/documents/upload` — upload UTF-8 text, Markdown, PDF, or DOCX (10 MiB maximum).
- `POST /api/v1/chat` — retrieve local context and answer with the configured Ollama model.
- `GET /docs` — local OpenAPI documentation.

Example request bodies:

```json
{"source":"knowledge/example.md","text":"Text to add to the local knowledge base."}
```

```json
{"question":"What does the local knowledge base say?"}
```

The first indexed document creates a Qdrant collection using the configured embedding dimension. The default is 768 for `nomic-embed-text`. If you change embedding models, use a new collection or rebuild the collection with that model's output dimension.
