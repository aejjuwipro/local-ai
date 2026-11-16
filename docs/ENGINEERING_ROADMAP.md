# Engineering roadmap: maintainability, delivery, and operations

**Status:** M1 complete; M2 configured, container build pending runner access; M3 operational tooling implemented, live performance baseline pending; M4 Jenkins base pipeline implemented; M5 RAG evidence timeout fixed and live-verified on active API port 8000; M6 full Jenkins deploy/monitor loop planned; M7 customer-platform scaffold added, service-image execution checks pending
**Last updated:** 2026-11-16

This roadmap turns the ongoing project requirements into reviewable milestones. Every implementation milestone must update this roadmap, `PROJECT_OVERVIEW.md`, the relevant user guide, and a milestone report in `docs/reports/` in the same change. Each milestone gets its own purpose-specific Git commit. CI must publish test and coverage reports on every run; deployment release steps must not require committing secrets.

## Milestones

### M1 — Modular engineering and CI quality gates

- Keep API, ingestion, project metadata, retrieval, providers, and workflows behind clear module boundaries.
- Separate runtime and development dependencies; document supported Python/runtime assumptions.
- Add CI for pull requests and branch pushes with tests, coverage, lint/static checks, and a downloadable report artifact.
- Establish a test/coverage baseline and record results in a dated milestone report.

**Acceptance:** CI installs from declared dependency files, all tests pass without Ollama/Qdrant services unless explicitly marked integration tests, reports are uploaded even on failure, and the baseline is checked in.

**Completed:** runtime and development dependencies are separated; Ruff/pytest settings are declared; GitHub Actions runs compile, lint, coverage-enabled tests, and always uploads JUnit/coverage artifacts. The MCP workflow unit test mocks stdio transport so CI does not launch a server process. Local results are recorded in [`docs/reports/2026-11-13-m1-engineering-quality.md`](reports/2026-11-13-m1-engineering-quality.md).

### M2 — Portable container and release delivery

- Build a non-root API container with a health check and external configuration/data mounts.
- Build/test the image in CI and publish version-tagged images to GHCR after a version tag is pushed.
- Provide deployment instructions for another machine, including Ollama/Qdrant URLs, persistent data, secrets, and Open WebUI connectivity.
- Do not deploy automatically to an unknown host. Host-level deployment needs an operator-selected target and credentials.

**Acceptance:** image builds locally/CI, secrets are supplied at runtime, data persists outside the image, and a tagged release publishes a versioned image when the repository has GitHub Actions and GHCR access.

**Implemented:** added a non-root Python API image, separate deployment Compose stack with persistent volumes and private API/Qdrant networking, CI image build, and semantic-tag GHCR release workflow. Compose configuration validates locally. The Docker socket is not accessible from this workspace and no Git remote is configured, so image build/publish acceptance awaits a permitted Docker runner and GitHub Actions run. Setup and rollback are documented in [`docs/DEPLOYMENT.md`](DEPLOYMENT.md); see the [M2 report](reports/2026-11-13-m2-container-delivery.md).

### M3 — Monitoring and performance reporting

- Expose low-cardinality API request, RAG, and ingestion metrics at an authenticated Prometheus-compatible endpoint.
- Add a repeatable API benchmark that measures health/readiness/model discovery and optionally a real project query, then emits JSON/Markdown with p50/p95 and status outcomes.
- Test metrics/auth and benchmark formatting without contacting external services; document how to collect an environment-specific report.
- Record a reproducible baseline report and its machine/model/service context; do not treat one machine's latency as a universal SLO.

**Acceptance:** metrics omit secrets and per-project high-cardinality labels; reports contain timestamp, target, iteration count, status, and latency percentiles; optional RAG measurements identify the selected project/model without printing the API key or question contents.

**Implemented:** standard-library Prometheus exposition at authenticated `/metrics`, request/RAG/ingestion counters and histograms, a Prometheus scrape example, and `scripts/performance_report.py` for health/readiness/model discovery with optional end-to-end project RAG timing. Unit results and runtime validation limits are in the [M3 report](reports/2026-11-13-m3-operations.md). A live latency baseline still needs the deployment's API, Ollama, Qdrant, and project documents.

### M4 — Shared Jenkins controller and project pipeline

- Provide a reusable Jenkins controller deployment independent of any one project.
- Keep builds on a labeled Python 3.13 agent; do not mount the host Docker socket into Jenkins.
- Provide a TLS-protected Docker-in-Docker build daemon on a private Compose network for image builds.
- Add a repository `Jenkinsfile` that runs syntax/lint/tests, archives JUnit/coverage reports, builds the API image, and publishes release tags to a configured generic container registry.
- Document first-run setup, agent registration, project onboarding, SCM/registry credentials, and how future projects reuse the controller.

**Acceptance:** Jenkins Compose validates, repository tests stay green, the pipeline uses only Jenkins credential IDs and no GitHub-specific step, reports archive in Jenkins, and no host Docker socket or DIND port is exposed. Actual Jenkins runtime verification is pending a Docker host with access to this repository.

**Implemented:** added a separate reusable Jenkins LTS controller stack, opt-in Python 3.13 WebSocket agent, private TLS Docker-in-Docker build service, generic repository `Jenkinsfile`, and setup/onboarding guide. The pipeline publishes semantic version tags only when a generic registry and Jenkins credential ID are configured. See [`docs/JENKINS.md`](JENKINS.md) and the [M4 report](reports/2026-11-13-m4-jenkins.md). This workspace has no accessible Docker daemon or configured Git remote, so service startup, agent connection, SCM checkout, and registry push remain pending on the user's Docker host and selected SCM.

### M5 — CPU-friendly RAG evidence verification and answer generation

- Bound evidence classification to a small number of complete retrieved passages and use compact, validated passage indexes.
- Disable model thinking for evidence classification and direct answer generation; cap generated tokens for both calls.
- Preserve fail-closed behavior, injection classification, project/version filters, and source attribution.
- Verify direct project chat and OpenAI-compatible non-streaming/streaming chat against the existing indexed knowledge document.

**Implemented:** the original five-passage/long-ID verifier timed out on the CPU-only local model. It now checks the top three full passages using integer indexes, `think=False`, deterministic output, and a bounded JSON response. Answer generation also disables thinking and caps output. Direct project chat, OpenAI-compatible non-streaming, and streaming requests all passed on active port 8000 with one source. Unit suite: 43 passed. See the [M5 report](reports/2026-11-13-m5-rag-reliability.md) and [live readiness checklist](PROJECT_STATUS.md).

### M6 — End-to-end Jenkins deploy, test, and monitor loop

- Extend Jenkins from branch test/build and tag publish to a gated remote Docker Compose deployment.
- Run post-deploy liveness/readiness, project model discovery, and an evidence-backed RAG smoke check; archive test, coverage, performance, and deployment reports.
- Roll back to the prior image tag when post-deploy health or RAG checks fail.
- Keep deployment disabled until the repository remote, registry, SSH target/credential, runtime configuration, and deployment approval policy are configured.

**Status:** planned. The M4 Jenkins controller, agent, and DinD containers are running, but authenticated job/agent state and a pipeline run have not been verified. The RAG path now passes live smoke checks on port 8000. Current results and required inputs are in [`docs/PROJECT_STATUS.md`](PROJECT_STATUS.md).

### M7 — Extensible customer-platform starter

- Provide a separate Laravel/PHP application scaffold, Go AI API adapter, and Rust coding-workflow service without restructuring the existing Python Local AI project.
- Compose PostgreSQL, Redis, Qdrant, and application services for loopback-only WSL2 development; connect Go to the existing Local AI API through configurable host routing.
- Add service health routes, a project-scoped AI request path, and tests for the exposed scaffold behavior.
- Keep generated-code execution out of scope until an isolated runner and human approval flow exist.

**Implemented:** added `templates/customer-platform/` with a Laravel API/UI starter, a Go adapter that forwards project-scoped chat to Local AI, a Rust proposed-patch path validator, development Compose, tests, and setup/security documentation. Compose syntax validation and available service checks are recorded in the [M7 report](reports/2026-11-16-m7-customer-platform-template.md). PHP/Go/Rust host toolchains are unavailable in this environment, so image-build acceptance remains pending.

## Report and commit convention

1. Before implementation, record the milestone scope and acceptance criteria here.
2. Implement one coherent milestone at a time.
3. Run its automated checks and generate a dated `docs/reports/` summary containing commit, checks, test count, coverage when available, artifact/report locations, performance environment, and known gaps. Never include secret values or document content.
4. Update the README, quickstart, and project overview when commands, deployment, modules, or operations change.
5. Commit only the files for that milestone with a detailed purpose-specific message. Keep unrelated staged files untouched.
6. For releases, push a version tag after the CI commit is on the configured remote. A deployment host is configured separately; no automatic remote deployment is enabled by this roadmap.

## Current platform boundaries

- Project-document RAG is isolated by project/document version; the existing shared-workspace MCP tools remain outside that query graph.
- CI unit tests should mock Ollama/Qdrant. Live integration and performance runs are opt-in because they depend on local services, model availability, hardware, and documents.
- The repository currently has no configured Git remote. GitHub workflows can be prepared locally, but GitHub-hosted CI and GHCR publication only start after the repository is pushed to a GitHub remote with package permissions enabled.
- Jenkins is an independent CI/CD option and can be reused across repositories. The agent still needs a Git remote reachable from its Docker network; Jenkins uses standard SCM checkout and generic registry credential IDs. Its privileged DIND daemon is isolated from the WSL host socket but should run trusted builds only.
- The root Local AI Docker Compose file remains its current Qdrant-only setup. The PHP/Go/Rust customer platform is an opt-in independent stack under `templates/customer-platform/`.
