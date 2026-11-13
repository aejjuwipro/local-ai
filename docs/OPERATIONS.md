# Monitoring and performance reports

The API exposes Prometheus text metrics at `GET /metrics`. The endpoint uses the same bearer key as project APIs so operational data is not public. It is excluded from the OpenAPI schema and does not record its own scrape requests.

## Metrics available

| Metric | Meaning | Labels |
|---|---|---|
| `local_ai_http_requests_total` | HTTP response counts, including rejected requests | method, route template, status |
| `local_ai_http_request_duration_seconds` | HTTP latency histogram | method, route template |
| `local_ai_project_rag_runs_total` | Project RAG answer, abstention, and failure counts | bounded outcome |
| `local_ai_project_rag_duration_seconds` | Full project workflow latency | bounded outcome |
| `local_ai_document_ingestions_total` | Per-document ingest results | indexed/failed status |

Labels use route templates such as `/api/v1/projects/{project_id}/chat`; raw paths, project IDs, source file names, prompts, answers, and API keys are not metric labels. Counters/histograms are held in process memory and reset when the API restarts.

Check locally without putting the key literal in shell history:

```bash
curl --header "Authorization: Bearer ${LOCAL_AI_API_KEY}" http://localhost:8000/metrics
```

## Prometheus scrape configuration

`monitoring/prometheus.example.yml` is a sample scrape job for Prometheus attached to the deployment `local-ai-net` Docker network. Store the API key in a protected file mounted at `/etc/prometheus/secrets/local-ai-api-key`, then load this config into Prometheus. For the WSL runner instead, change the target to a reachable Docker host address, for example `host.docker.internal:8000`; do not expose the metrics endpoint on an untrusted network.

Example p95 query across HTTP routes:

```promql
histogram_quantile(
  0.95,
  sum by (le) (rate(local_ai_http_request_duration_seconds_bucket[5m]))
)
```

For a specific route, group/filter by its route-template label. RAG workflow latency is available from `local_ai_project_rag_duration_seconds_bucket`; ingestion totals can be graphed by status. The exposition is Prometheus-compatible text; scrape authorization uses the documented bearer `credentials_file` field in Prometheus [HTTP configuration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/).

## Generate a performance report

Keep the API running. Provide the API key through the shell environment, then measure process health, dependency readiness, and authenticated project-model discovery:

```bash
python scripts/performance_report.py \
  --base-url http://localhost:8000 \
  --iterations 10 \
  --format markdown \
  --output reports/local-api-performance.md
```

The report includes generation time, target origin, Python/platform, success/status counts, and min/mean/p50/p95/max latency. Use JSON with `--format json` for automation. Reports written under root `reports/` are ignored by Git because they vary by machine.

To include a real project RAG request, pass both project ID and question:

```bash
python scripts/performance_report.py \
  --base-url http://localhost:8000 \
  --project-id YOUR_PROJECT_ID \
  --question "What milestones are stated in the project documents?" \
  --iterations 3 \
  --output reports/project-rag-performance.md
```

This repeats the question the requested number of times and therefore invokes Ollama/Qdrant repeatedly. Start with a small count. The report identifies the project and selected Open WebUI model ID but deliberately excludes the API key, question text, and response content. No performance baseline is committed as a universal target: results depend on the machine, model, document size, Ollama load, and Qdrant data.

## How to read the numbers

- Compare p50 for typical latency and p95 for slower requests; also review status counts so fast failures are not mistaken for good performance.
- Readiness includes dependency checks and model-list timing is a metadata/API operation; neither represents RAG latency.
- Use `project_rag_chat` to measure end-to-end query latency including embeddings, Qdrant, evidence classification, and answer generation.
- Record hardware, model versions, and whether models were already loaded when comparing deployments. The script records Python/platform and selected project model; capture the rest in the report notes.
