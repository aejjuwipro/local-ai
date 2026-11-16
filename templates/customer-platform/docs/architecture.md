# Architecture and boundaries

```mermaid
flowchart LR
    Browser --> Web[Laravel web/API]
    Web --> Go[Go AI orchestrator]
    Go --> LocalAI[Existing Local AI FastAPI]
    LocalAI --> Ollama[Ollama]
    LocalAI --> Qdrant[Qdrant]
    Web --> PG[(PostgreSQL)]
    Web --> Redis[(Redis)]
    Web -. proposed patch metadata .-> Rust[Rust coding service]
```

The Laravel application is the customer-facing boundary. The Go service is the application adapter for Local AI and future provider routing. The current Local AI FastAPI service remains responsible for its RAG database and evidence workflow. The Rust service is an early coding-workflow scaffold; it does not execute generated code.

Keep HTTP contracts in `contracts/openapi/`. The template initially uses HTTP/JSON between services to keep local development inspectable. Introduce a broker or gRPC only when measured volume, independent ownership, or streaming requirements justify it.

In development, Compose shares infrastructure containers while each service owns its schema and migrations. Do not let the Laravel application write service-owned tables. For production, add authentication, per-customer authorization, TLS, secret management, database backups, tracing, alerting, and deployment policies before public exposure.
