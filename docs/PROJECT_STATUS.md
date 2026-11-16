# Local AI readiness checklist

**Checked:** 2026-11-13  
**Target:** Active API at `127.0.0.1:8000`; knowledge project `local-ai-dev-knowledge`.
**Scope:** Read-only endpoint smoke checks plus bounded model diagnostics. No documents or containers were deleted or deployed.

> The separate PHP/Go/Rust customer-platform starter was added on 2026-11-16. Its Compose build, service tests, and local health checks are recorded in the [M7 template report](reports/2026-11-16-m7-customer-platform-template.md); it is not part of the Local AI API deployment.

## Live endpoint checklist

| Area / endpoint | Result | Evidence and limits |
|---|---|---|
| `GET /api/v1/health` | **PASS** | Returned HTTP 200. API process responds. |
| `GET /api/v1/ready` | **PASS** | Returned HTTP 200. The API reached its configured Ollama and Qdrant clients. |
| Protected API authentication | **PASS** | Protected project listing succeeded with the configured key; an unauthenticated request returned HTTP 401. The key was not displayed. |
| `GET /api/v1/projects` | **PASS** | Returned HTTP 200. The knowledge project is present. |
| Document upload and listing | **PASS** | The history document upload returned HTTP 200 and indexed one document. The listing confirms `knowledge/local-ai-chat-history.md` is indexed at its current version; two versions are tracked. |
| `GET /v1/models` | **PASS** | Returned HTTP 200 and listed the project-specific model. |
| `GET /metrics` | **PASS** | Returned HTTP 200 with five metric families. Prometheus scraping/retention was not checked. |
| `POST /api/v1/projects/{project_id}/chat` | **PASS** | Active API on port 8000 returned HTTP 200, `evidence_status: passed`, and one source. |
| `POST /v1/chat/completions` non-streaming | **PASS** | Active API on port 8000 returned HTTP 200, `evidence_status: passed`, one source, and the expected project ID. |
| `POST /v1/chat/completions` streaming | **PASS** | Active API returned HTTP 200, emitted `[DONE]`, and carried `evidence_status: passed` with one source. |
| Open WebUI page at `127.0.0.1:3000` | **PASS: page only** | Returned HTTP 200. The Open WebUI container's connection to the Local AI API/model was not verified from inside Docker. |
| Jenkins page at `127.0.0.1:8081/login` | **PASS: controller page only** | Returned HTTP 200. Anonymous Jenkins API access returned HTTP 403, as expected for protected data. Job and agent state could not be inspected. |
| Docker Engine / container status | **PASS: read-only inventory** | Docker listed Jenkins controller/agent/DinD, Qdrant, and Open WebUI as running. The API is a native Uvicorn process; no image build or deployment was attempted. |

### RAG diagnostic detail

Qdrant returned five candidates, but classifying all five while returning long evidence IDs exceeded the CPU-only Qwen 3.5 runtime budget; a bounded request timed out, and a limited output budget could truncate the JSON. The verifier now classifies the top three complete passages using compact integer indexes, `think=False`, deterministic sampling, and a 128-token output cap. Answer generation also disables thinking and caps output at 512 tokens. The compact verifier returned valid structured output in about 16 seconds. Direct, OpenAI-compatible non-streaming, and streaming requests all returned `passed` evidence with one source on the active API at port 8000. Ollama's active model reported zero VRAM use, so query latency remains machine-dependent. The temporary port 8001 verification server was stopped. The normal API uses Uvicorn reload and picked up the code changes.

## Code/test/deployment checklist

| Capability | Status | Current state |
|---|---|---|
| Project/document isolation | **IMPLEMENTED** | SQLite tracks project/document/version records; Qdrant queries filter by project and current versions. |
| Single/multi-document and ZIP ingestion | **IMPLEMENTED; unit tested** | API supports independent document records and safe archive ingestion. Only the history Markdown upload was live-verified in this check. |
| LangGraph RAG and evidence check | **IMPLEMENTED; live-verified** | Scoped retrieval and compact evidence classification pass on port 8000. |
| OpenAI-compatible model catalog/chat | **IMPLEMENTED; live-verified** | Model catalog, non-streaming chat, and streaming chat passed with source metadata on port 8000. |
| MCP workspace tools | **IMPLEMENTED; separate path** | Read-only tools remain scoped to shared `projects/`; not invoked by uploaded-document RAG. Live MCP integration was not tested in this smoke check. |
| Automated project tests | **PASS** | Latest local run: **43 passed**. These unit tests mock external dependencies; they do not replace live RAG checks. |
| Docker deployment packaging | **IMPLEMENTED; runtime pending** | API/Qdrant Compose and Dockerfile exist. This workspace cannot inspect Docker containers or run the image. |
| Jenkins basic CI pipeline | **IMPLEMENTED; runtime pending** | Current Jenkinsfile has checkout, Python quality/tests, image build, and release-tag registry push. Jenkins login page responds, but no job run or agent status was verified. |
| Jenkins deploy stage | **PENDING** | No target host, SSH credential, deployment approval policy, or deploy job configuration is established. |
| Jenkins post-deployment monitoring | **PENDING** | No pipeline health/readiness/RAG/performance gate or rollback action exists yet. API metrics and a benchmark script are implemented separately. |
| Monitoring/performance | **PARTIALLY IMPLEMENTED** | Authenticated metrics and report generator exist. A live Prometheus scrape, sustained monitoring, thresholds/alerts, and representative performance baseline remain pending. |
| End-user guides | **IMPLEMENTED** | README, quickstart, deployment, operations, Jenkins, project overview, and RAG plan are present. |
| Multi-user authorization | **PENDING** | One shared bearer key protects all projects; project isolation does not provide user/role access control. |
| Backup/restore procedure | **PARTIALLY DOCUMENTED** | Data locations are documented; automated backup, restore rehearsal, and retention policy remain pending. |

## Established so far

- FastAPI, project-scoped document/version tracking, Qdrant retrieval, Ollama embeddings/chat integration, and a LangGraph RAG workflow are implemented.
- Open WebUI has an OpenAI-compatible API path and a project model catalog. Its page is reachable locally, but container-to-API connectivity has not been proven from this workspace.
- The user knowledge document is indexed in project `local-ai-dev-knowledge` (`fddf06e88a3e44df961c8dcf9c3cb661`) at source path `knowledge/local-ai-chat-history.md`.
- The Python unit suite passes (43 tests), CI configuration exists, and API metrics/performance-report code is available.
- Jenkins controller, agent, and DinD containers are running; the controller responds on port 8081. Its configured jobs and agent connection state remain unknown because Jenkins requires authentication.

## In progress / immediate blockers

1. **Verify Open WebUI end to end:** confirm its configured OpenAI connection points at this API, refresh the project model list, and complete one evidence-backed browser query from the container.
2. **Verify Jenkins execution:** configure a Git remote/mirror, confirm the labeled agent is online, run the current pipeline, and confirm archived test/coverage artifacts.

## Pending for end-user readiness

- A successful evidence-backed browser query through Open WebUI; direct and OpenAI-compatible API routes are already passing on port 8000.
- A verified Docker deployment on the target host, with persistent volumes, tested Ollama reachability, and a documented rollback.
- A configured Git remote, Jenkins job/agent, registry credentials, and a successful test/build/publish run.
- A gated Jenkins deployment stage and post-deploy smoke/performance checks with a rollback decision.
- A real monitoring scrape and baseline report for the target machine/model; define useful latency/error thresholds.
- Test restore from backup and decide access-control expectations if multiple people will use the service.

## Next Jenkins milestone: full CI/CD and operations loop (M6)

The M4 pipeline is a base CI/build/release pipeline, not yet full CI/CD. The planned M6 pipeline should:

1. Run checkout, lint, unit/integration checks, JUnit/coverage publication, and Docker image build on pull requests/branches.
2. Publish immutable versioned images to the configured registry on release tags using least-privilege Jenkins credentials.
3. Deploy only when a deployment target is configured and a release is approved. Use a remote Docker/Compose host over SSH; keep runtime secrets on that host or in Jenkins credentials, never in Git or artifacts.
4. Run post-deploy liveness/readiness checks, authenticated model discovery, an evidence-backed project smoke query, and a bounded performance report. Fail the deployment if the RAG check abstains or returns no source.
5. Record the deployed image/tag, test and coverage artifacts, health/performance results, and rollback outcome in Jenkins. Roll back to the previous image tag if post-deploy checks fail.

**Required before a real deploy can run:** reachable Git remote, registry hostname/image path, Jenkins credential IDs, deployment host and SSH identity/host-key trust, remote Compose env/secrets, and the project/question to use for an evidence-backed smoke query. Until these are configured, the deploy stage must stay disabled/manual.

## Security and reliability risks

- The live Qdrant client emitted a warning that an API key is used over an insecure HTTP connection. Current dev Qdrant binding is loopback, but any cross-host or untrusted-network path should use TLS or a protected tunnel.
- The API bearer key is shared across all projects. Do not expose the API or metrics endpoint on an untrusted network; add TLS and per-user authorization before multi-user use.
- Jenkins' Docker-in-Docker build service is privileged. Restrict jobs/credentials to trusted repositories and do not treat the shared agent as a hostile-code sandbox.
- `GET /api/v1/ready` confirms dependency contact, not that chat generation is fast or that evidence verification succeeds. Keep a bounded RAG check in acceptance/monitoring.

## Verification boundaries

The endpoint checks used the configured local API key without printing it. No document content or model answer was included in this status document. Docker inventory was read-only; the live Open WebUI-to-API container path, Jenkins job/agent status, image build, and deployment remain unverified.
