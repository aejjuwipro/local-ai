from types import SimpleNamespace

import asyncio
import re
from types import SimpleNamespace

from fastapi import Request
from fastapi.responses import Response
from pydantic import SecretStr

from app import main
from app.observability.metrics import (
    record_document_ingestion,
    record_http_request,
    record_rag_run,
    render_metrics,
)
from app.workflows import project_rag


def test_metrics_report_low_cardinality_counters_and_histograms():
    record_http_request("POST", "/api/v1/projects/{project_id}/chat", 200, 0.025)
    record_rag_run("answered", 0.4)
    record_document_ingestion("indexed")

    report = render_metrics().decode("utf-8")

    assert 'local_ai_http_requests_total{method="POST",route="/api/v1/projects/{project_id}/chat",status="200"}' in report
    assert "local_ai_http_request_duration_seconds_bucket" in report
    assert re.search(
        r'local_ai_http_request_duration_seconds_bucket\{method="POST",route="/api/v1/projects/\{project_id\}/chat",le="0.025"\} [1-9]\d*',
        report,
    )
    assert re.search(r'local_ai_project_rag_runs_total\{outcome="answered"\} [1-9]\d*', report)
    assert re.search(r'local_ai_document_ingestions_total\{status="indexed"\} [1-9]\d*', report)
    assert "project_id=\"secret-project-id\"" not in report


def test_metrics_endpoint_requires_bearer_key_and_exports_prometheus_text(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: SimpleNamespace(local_ai_api_key=SecretStr("metrics-test-key")),
    )
    def make_request(authorization=""):
        headers = [(b"authorization", authorization.encode())] if authorization else []
        return Request(
            {"type": "http", "method": "GET", "path": "/metrics", "headers": headers}
        )

    async def call_next(_request):
        return Response("ok")

    unauthorized = asyncio.run(main.require_local_api_key(make_request(), call_next))
    authorized = asyncio.run(
        main.require_local_api_key(make_request("Bearer metrics-test-key"), call_next)
    )
    exported = main.metrics_endpoint()

    assert unauthorized.status_code == 401
    assert authorized.status_code == 200
    assert "text/plain" in exported.headers["content-type"]
    assert b"local_ai_http_requests_total" in exported.body


def test_http_middleware_records_route_template_not_raw_path():
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/projects/private-project/chat",
            "headers": [],
            "route": SimpleNamespace(path="/projects/{project_id}/chat"),
        }
    )

    async def call_next(_request):
        return Response("ok", status_code=202)

    response = asyncio.run(main.observe_http_requests(request, call_next))
    report = render_metrics().decode("utf-8")

    assert response.status_code == 202
    assert 'route="/projects/{project_id}/chat"' in report
    assert "private-project" not in report


def test_project_graph_wrapper_records_answer_and_failure_outcomes(monkeypatch):
    outcomes = []

    class FakeGraph:
        async def ainvoke(self, state):
            if state.get("fail"):
                raise RuntimeError("expected test failure")
            return {"evidence": [{"evidence_id": "doc:v1:0"}]}

    monkeypatch.setattr(project_rag, "project_rag_graph", FakeGraph())
    monkeypatch.setattr(
        project_rag,
        "record_rag_run",
        lambda outcome, duration: outcomes.append((outcome, duration)),
    )

    answered = asyncio.run(project_rag.invoke_project_rag({}))
    try:
        asyncio.run(project_rag.invoke_project_rag({"fail": True}))
    except RuntimeError:
        pass
    else:
        raise AssertionError("Expected the fake graph failure to be re-raised")

    assert answered["evidence"]
    assert [outcome for outcome, _duration in outcomes] == ["answered", "failed"]
    assert all(duration >= 0 for _outcome, duration in outcomes)
