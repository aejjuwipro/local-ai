# M3 report: monitoring and performance reporting

- Date: 2026-11-13
- Milestone: M3 from [engineering roadmap](../ENGINEERING_ROADMAP.md)
- Commit: `feat(ops): add API metrics and performance reporting` (this milestone)
- Python used for verification: 3.13.18 (`.venv`)

## Changes

- Added authenticated Prometheus text metrics at `/metrics` using standard-library counters, histograms, and a lock-protected registry; no monitoring package was installed or added.
- Recorded bounded HTTP route/status latency, project RAG outcomes/duration, and indexed/failed document counts. Raw paths, project IDs, source names, prompts, answers, and API keys are not metric labels.
- Added a Prometheus scrape example using a bearer credentials file.
- Added `scripts/performance_report.py` for health, readiness, model discovery, and optional end-to-end project RAG timing. Reports include p50/p95, min/mean/max, status counts, target, Python/platform, and optional project/model identity while excluding key, question, and answer text.
- Added store tests for version-tagged Qdrant points, mandatory project/current-version filters, and scoped deletion; added project API tests for independent paths, scoped chat, empty-project abstention, and scoped deletion.
- Added unit coverage for metric exposition/auth, template labels, RAG outcome instrumentation, percentile calculations, benchmark routing, and report privacy. Updated Open WebUI adapter tests to patch the instrumented workflow entry point.
- Documented operational use, PromQL, performance report commands, and the environment details needed for comparisons.

## Verification

| Check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | Passed: 42 tests in 1.39 seconds |
| `.venv/bin/python -m compileall -q app scripts mcp-servers/restricted-dev/server.py` | Passed |
| `.venv/bin/python scripts/performance_report.py --help` | Passed |
| `git diff --check` | Passed |
| Metrics route over a local HTTP listener | Not verified: local socket access is blocked in this workspace; middleware, auth, endpoint response, and exposition are unit-tested directly |
| Real API/Ollama/Qdrant performance run | Not run: no reachable API/Docker service and no selected live project in this workspace |
| Ruff/coverage CI | Not run locally: these tools are declared for GitHub CI but absent from the current environment; this checkout has no Git remote |

## Report artifacts

Operational reports are machine-specific. Generate them with `scripts/performance_report.py` and save under ignored root `reports/`. Run a small number of RAG iterations first; every RAG sample invokes the configured local models. The report template and sample Prometheus job are `docs/OPERATIONS.md` and `monitoring/prometheus.example.yml`.

## Known gaps

- Prometheus collection and a live latency baseline still need a reachable deployment. No Prometheus/Grafana server or dashboard has been added to the local service stack.
- Histograms are process-local and reset when the API restarts; Prometheus should scrape them regularly.
- RAG latency varies with hardware, model load, document content, and Qdrant state. The script records no universal SLO and does not print question/response text.
