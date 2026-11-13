# Engineering roadmap: maintainability, delivery, and operations

**Status:** M1 complete; M2 implementation in progress
**Last updated:** 2026-11-13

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

### M3 — Monitoring and performance reporting

- Expose low-cardinality API request, RAG, and ingestion metrics at an authenticated Prometheus-compatible endpoint.
- Add a repeatable API benchmark that measures health/readiness/model discovery and optionally a real project query, then emits JSON/Markdown with p50/p95 and status outcomes.
- Test metrics/auth and benchmark formatting without contacting external services; document how to collect an environment-specific report.
- Record a reproducible baseline report and its machine/model/service context; do not treat one machine's latency as a universal SLO.

**Acceptance:** metrics omit secrets and per-project high-cardinality labels; reports contain timestamp, target, iteration count, status, and latency percentiles; optional RAG measurements identify the selected project/model without printing the API key or question contents.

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
- The only Docker Compose service currently defined is Qdrant. Deployment packaging is a separate path and will not silently replace the existing local setup.
