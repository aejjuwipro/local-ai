import json

from scripts.performance_report import format_markdown, percentile, run_benchmark

PROJECT_ID = "a" * 32


class FakeResponse:
    status = 200

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_exc_info):
        return None

    def read(self):
        return self.body


def test_percentile_uses_nearest_rank_and_handles_no_samples():
    assert percentile([10, 20, 30, 40], 0.5) == 20
    assert percentile([10, 20, 30, 40], 0.95) == 40
    assert percentile([], 0.95) is None


def test_benchmark_report_includes_rag_latency_without_question_or_api_key():
    secret = "benchmark-secret-key"
    question = "sensitive question text"

    def fake_open(request, timeout):
        assert timeout > 0
        assert request.get_header("Authorization") == f"Bearer {secret}"
        if request.full_url.endswith("/v1/models"):
            body = {"data": [{"id": f"local-ai-project-demo-{PROJECT_ID}"}]}
        elif request.full_url.endswith("/v1/chat/completions"):
            body = {"choices": [{"message": {"content": "private answer text"}}]}
        else:
            body = {"status": "ok"}
        return FakeResponse(json.dumps(body).encode())

    report = run_benchmark(
        "http://localhost:8000",
        secret,
        iterations=2,
        timeout=3,
        project_id=PROJECT_ID,
        question=question,
        opener=fake_open,
    )
    rendered = json.dumps(report) + format_markdown(report)

    assert [row["name"] for row in report["endpoints"]] == [
        "health",
        "readiness",
        "model_catalog",
        "project_rag_chat",
    ]
    assert report["endpoints"][-1]["successes"] == 2
    assert report["endpoints"][-1]["latency_ms"]["p95"] is not None
    assert secret not in rendered
    assert question not in rendered
    assert "private answer text" not in rendered
