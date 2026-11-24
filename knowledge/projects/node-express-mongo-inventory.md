# Node Express Mongo and Local AI inventory reconciliation

**Updated:** 2026-11-20  
**Comparison:** Node Users application repository versus the Local AI platform
at `/home/an20664901/local-ai`.

## Reconciliation result

The service, endpoint, screen, and tool categories discovered in the available
project records are represented below. There are **no unlisted items within
the inspected inventories**. The two systems are not feature-equivalent:
Local AI's project RAG and read-only MCP are not substitutes for the Node
project's APIs, Docker/Java/Kafka services, browser automation, or CI execution.
Those capability gaps are listed rather than hidden.

History coverage is limited to two locally available project sessions (Nov
17–19 and Nov 20); the cloud history lookup returned no additional records.
See [`node-express-mongo-history.md`](node-express-mongo-history.md).

## Node Users application inventory

### Project-owned application services

| Service | Runtime | Responsibility | Routing |
|---|---|---|---|
| Node Users API | Node.js / Express | Node auth, profile, generic items, static browser UI | Direct on `:3001`; through gateway under `/node/**` |
| Registration service | Java / Spring Boot | Java email/mobile registration, login, JWTs, notification workflow | Gateway `/auth/**` |
| API Gateway | Java / Spring Cloud Gateway | Public routing and web-origin CORS | Host `:3003`; `/auth`, `/node`, `/rewards`, `/points` |
| Reward service | Java / Spring Boot | Points, catalog, redemption, Kafka fulfillment, expiry/reconciliation | Gateway `/rewards/**` and `/points/**` |

MongoDB, Redis, Kafka, Mailpit, and monitoring services are supporting
infrastructure. The daily points scheduler runs in Reward; it is not a fifth
application service.

### API endpoints

**Node API** (direct paths; gateway adds `/node`):

- `GET /`, `GET /health/live`, `GET /health/ready`, `GET /metrics`
- `POST /auth/register`, `POST /auth/login`
- `POST /auth/mobile/request-otp`, `POST /auth/mobile/verify-otp`,
  `GET /auth/me`
- `GET /users/me`, `PATCH /users/me`, `PATCH /users/me/password`
- `POST /users/me/contact-verification/request`,
  `POST /users/me/contact-verification/verify`
- `POST /items`, `GET /items`

**Java Registration** (gateway `/auth`):

- `POST /auth/register`
- `POST /auth/email/request-verification`
- `POST /auth/email/verify`
- `POST /auth/login`
- `POST /auth/mobile/request-otp`
- `POST /auth/mobile/verify-otp`

**Reward**:

- `GET /rewards`
- `GET /points/balance`
- `GET /points/transactions`
- `POST /points/fulfill` (trusted fulfillment key; not a browser/user endpoint)
- `POST /rewards/{rewardId}/redeem` (Bearer JWT and idempotency key)

**Gateway / monitoring**: `/actuator/health`, `/actuator/info`,
`/actuator/metrics`, and `/actuator/prometheus`, in addition to the four
service route groups above.

### Browser screens

- `/login`, `/registration`: Node auth.
- `/dashboard`: profile, contact verification, password, items, and Rewards
  summary.
- `/java-auth`: Java email registration/verification/login and mobile OTP
  registration/login.
- `/rewards`: authenticated balance, catalog, transaction history, and demo
  redemption.
- `/client-config`: browser-safe public gateway configuration.

There is deliberately no browser point-award control. `/items` is currently
unauthenticated and global; the regression report calls this out.

## Local AI platform inventory

### Knowledge and application APIs

- Project-scoped RAG creates/lists projects, uploads/list/deletes/version-tracks
  documents, safely ingests ZIP archives, and answers project-scoped questions.
- OpenAI-compatible routes expose per-project model listing and chat
  completions.
- Health/readiness and Prometheus metrics support service operations.
- SQLite stores project/document/version metadata; Qdrant stores scoped
  vectors; Ollama and LangChain embeddings serve retrieval/generation.
- This is retrieval augmentation, not fine-tuning. The repository has no
  fine-tuning trainer or model-weight update path. The current configured chat
  model is `qwen3.5:4b`; the embedding default is `nomic-embed-text:latest`.

### Restricted development MCP inventory

The MCP server is rooted at `~/local-ai/projects` and exposes seven read-only
tools:

- `workspace_info`
- `list_files`
- `read_file`
- `search_source`
- `git_status`
- `git_diff`
- `git_log`

Project-document RAG does not call these shared-workspace tools because they
are not the uploaded document evidence boundary.

## Tool and agent reconciliation

### Used to build and verify this application

- Copilot SDK assistant in VS Code, using workspace reads/search, scoped edits,
  shell commands, and parallel inspection.
- Node.js, npm, Git, Docker/Compose, Java/Maven, and curl.
- Playwright browser interaction for the regression and Java/Rewards UI checks.
- Local session-history search to consolidate the two available project
  conversations.
- **No delegated coding/review agent and no MCP server were used** in the
  recorded implementation work. Available tools are not the same as tools
  actually invoked.

### Local AI gaps (not added as MCP tools)

- No arbitrary-repository file write/edit capability.
- No general shell, Docker/Compose, Maven, or project test runner.
- No browser/Playwright control.
- No Git commit/push or GitHub workflow tool in the restricted MCP allowlist.
- No coding-agent execution workflow. `agents/restricted-agent/test_ollama.py`
  is an Ollama connectivity test, not a project coding agent.
- No model fine-tuning pipeline. A sanitized SFT dataset is provided as data
  only; it does not train or modify weights.

No broader MCP filesystem access or write/shell tools were added. Project
documents remain available through the existing authenticated project RAG
workflow.

## Source documents

- [Project architecture and API reference](/home/an20664901/projects/node-express-mongo/docs/project-architecture-and-api.md)
- [Playwright regression report](/home/an20664901/projects/node-express-mongo/docs/regression-test-report.md)
- [`node-express-mongo.md`](node-express-mongo.md)
- [`node-express-mongo-history.md`](node-express-mongo-history.md)
- [`copilot-sdk-workflow.md`](../copilot-sdk-workflow.md)

