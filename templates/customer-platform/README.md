# Customer Platform Starter

A development starter for a customer-facing AI application using Laravel/PHP, Go, Rust, Docker Compose, and the existing Local AI API. This is a scaffold, not a production-ready customer system: authentication/authorization, tenant enforcement, migrations, durable job processing, and a real code-generation sandbox must be completed before exposing it to users.

## Services

| Service | Port | Purpose |
|---|---:|---|
| Laravel web/API | 18080 | Customer-facing application and API-for-frontend |
| Go AI orchestrator | 18081 | Project-scoped bridge to Local AI using its bearer key |
| Rust coding service | 18082 | Validates proposed patch paths; it does not write or execute code |
| PostgreSQL | internal | Application data |
| Redis | internal | Future queue/cache backend |
| Qdrant | internal | Optional vector store for application-owned retrieval |

The Go service calls the existing Python Local AI API. Ollama remains outside this Compose stack and is reached by the Local AI service. `LOCAL_AI_API_KEY` is passed only from the local environment to the Go service and is never returned by its endpoints.

## Start on WSL2

Keep this repository in the WSL Linux filesystem (for example `~/local-ai`), not under `/mnt/c`; Docker documents better bind-mount performance and file-change notifications from the Linux filesystem: <https://docs.docker.com/desktop/features/wsl/best-practices>.

From this directory:

```bash
cp .env.example .env
```

Edit `.env` locally. Set `LOCAL_AI_API_KEY` to the same key configured by the existing Local AI API. Do not commit `.env` or put real secrets in `compose.yaml`.

Generate an application key without printing it, then place the output in the `APP_KEY` line of `.env`:

```bash
APP_KEY_VALUE="base64:$(openssl rand -base64 32 | tr -d '\n')"
sed -i "s|^APP_KEY=.*|APP_KEY=$APP_KEY_VALUE|" .env
unset APP_KEY_VALUE
```

If Local AI runs directly in WSL, set `LOCAL_AI_API_URL` to an address reachable from containers. The default `host.docker.internal` alias is configured with `host-gateway`; confirm the Local AI listener accepts bridge traffic and that the WSL firewall permits it. Do not expose Ollama or Local AI publicly.

Build and start:

```bash
docker compose up --build
```

Check services:

```bash
curl -fsS http://127.0.0.1:18080/api/health
curl -fsS http://127.0.0.1:18081/healthz
curl -fsS http://127.0.0.1:18082/healthz
```

Open `http://127.0.0.1:18080` for the starter chat form. It sends a project ID and question to Laravel, which forwards them through Go to the existing project-scoped Local AI endpoint. The key stays server-side.

Ask a question against an existing Local AI project (replace the project ID):

```bash
curl -fsS http://127.0.0.1:18080/api/v1/ai/answer \
  -H 'Content-Type: application/json' \
  -d '{"project_id":"0123456789abcdef0123456789abcdef","question":"What does this project document say?"}'
```

The PHP endpoint forwards to Go; Go calls the project-scoped Local AI API. Local AI remains responsible for project isolation, retrieval, evidence checks, and the model answer.

Stop services while retaining named database/vector volumes:

```bash
docker compose down
```

Do not add `--volumes` unless intentionally deleting the development database and vector data.

## Extend safely

- Put customer-facing routes, validation, authentication, and authorization in Laravel.
- Put cross-provider routing and asynchronous integration boundaries in Go. Add a worker only with a real queue contract and idempotent job handling.
- Keep Rust code-task APIs separate. The current path validator is only a lexical check; it is not a filesystem sandbox and must not be treated as permission to execute generated code.
- Publish API contracts under `contracts/openapi/`; version changes and add contract tests before changing consumers.
- Give each service ownership of its schema/data. PostgreSQL is shared as a server in development, but services must not write another service's tables.
- Add project/customer authorization before exposing the API beyond loopback. A project ID is not an authorization token.
- Compose passes development credentials as container environment variables. Use a deployment secret manager or mounted secrets for production.
- Code-generation work should produce a reviewable patch, use an isolated workspace with resource/network limits, run tests without secrets, and require human approval before merge or deployment.

## Development checks

```bash
docker compose config -q
docker compose build
```

Service-level checks are documented in each service directory. `docker compose build` downloads base images and language dependencies on the first run.

The PHP Composer lockfile and Rust Cargo lockfile are checked in so repeat builds use resolved dependency versions. Go formatting, Go unit tests, Rust unit tests, and the Laravel PHPUnit suite run as image-build gates.
