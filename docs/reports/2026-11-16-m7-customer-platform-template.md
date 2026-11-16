# M7 milestone report: customer-platform starter

**Date:** 2026-11-16  
**Scope:** Add an opt-in Laravel/PHP, Go, and Rust application scaffold under `templates/customer-platform/` without replacing the existing Python Local AI service.  
**Status:** Compose builds, language tests, and local service smoke checks pass. The Local AI upstream was not called during the live smoke check.

## Delivered

- Laravel 13/PHP web application with a browser question form, health endpoint, input validation, and server-side forwarding route.
- Go AI orchestrator validates project ID/question bounds and forwards to the existing project-scoped Local AI endpoint with its bearer key. Unit tests cover health, invalid project IDs, request forwarding, and key non-disclosure.
- Rust coding-agent service provides health and lexical proposed-patch path validation. It does not generate, write, or execute code and is not a sandbox.
- Docker Compose development stack with PHP, Go, Rust, PostgreSQL, Redis, and Qdrant. Host ports bind to loopback on 18080–18082 because port 8081 was already in use on the development host.
- `.env.example`, generated-key setup, WSL2 bind-mount guidance, service architecture, extension boundaries, and security limits.
- Composer and Cargo lockfiles; Docker builds run service tests and Go formatting checks.
- Root README, project overview, engineering roadmap, and readiness checklist now link to the separate scaffold.

## Verification

| Check | Result |
|---|---|
| Customer-platform `docker compose config -q` | Passed |
| Laravel PHPUnit | **4 tests, 10 assertions passed** in the PHP 8.3 image build |
| Go formatting and unit tests | Passed; **3 tests** |
| Rust unit tests | Passed; **2 tests** |
| Customer-platform image builds | PHP, Go, and Rust images built successfully; build stages ran their test suites |
| Compose runtime smoke check | Passed: Laravel page and health endpoint, Go health endpoint, Rust health endpoint and accepted/rejected patch paths |
| Existing Local AI unit suite | **43 passed** |
| `git diff --check` | Passed |

Compose services used local-only placeholder credentials for smoke checks. The test stack was stopped afterward with `docker compose down`; its named volumes were retained. The smoke check did not submit a question to the existing Local AI API, so WSL host routing and a real project response still need an end-to-end check with the user's local configuration.

## Workflow and integrations

- **MCP tools changed:** none. The PHP → Go → Local AI path uses HTTP and does not invoke MCP.
- **LangGraph/LangChain changes:** none. Local AI continues to run its existing project RAG graph when the Go adapter calls it.
- **PHP integration:** Laravel HTTP client sends the request and Local AI bearer key from the server to Go; the browser never receives that key.
- **Go integration:** standard-library `net/http` forwards to `/api/v1/projects/{project_id}/chat` and limits response size.
- **Rust integration:** Axum provides `/v1/patches/validate-paths`; the lexical check only rejects unsafe-looking paths and cannot authorize filesystem writes or code execution.

## Remaining work before customer use

- Add login, role/project authorization, tenant-aware database records, CSRF/rate-limit policy, and audit logging. The current sample routes are for loopback-only development.
- Add Laravel migrations and define database/schema ownership; Redis is provisioned but no worker consumes queued jobs yet.
- Verify the Go adapter against a real Local AI API from inside Docker, with the actual project ID and locally configured key.
- Add the requested provider fallback and `CheckOnline` only as a separately approved, opt-in integration; it is not part of this scaffold.
- For vibe coding, build an isolated workspace runner with resource/network limits, patch review, and explicit human approval. The current Rust path validator does not provide those controls.
- Pin the Qdrant image to an approved version or digest before using this Compose file in CI or deployment. Production images, TLS, external secret management, backup/restore, and deploy/rollback automation are also pending.
