"""Measure Local AI API latency without writing prompts or responses to the report."""

import argparse
import json
import math
import os
import platform
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(fraction * len(ordered)) - 1)
    return ordered[index]


def summarize_samples(name: str, samples: list[tuple[str, float]]) -> dict:
    durations = [duration * 1_000 for _status, duration in samples]
    statuses = Counter(status for status, _duration in samples)
    successful = statuses.get("200", 0)
    latency = None
    if durations:
        latency = {
            "min": round(min(durations), 3),
            "mean": round(sum(durations) / len(durations), 3),
            "p50": round(percentile(durations, 0.50), 3),
            "p95": round(percentile(durations, 0.95), 3),
            "max": round(max(durations), 3),
        }
    return {
        "name": name,
        "iterations": len(samples),
        "successes": successful,
        "statuses": dict(sorted(statuses.items())),
        "latency_ms": latency,
    }


def _safe_target(base_url: str) -> str:
    parsed = urlsplit(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Base URL must be an HTTP(S) origin")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Base URL may not contain credentials, query, or fragment data")
    if parsed.path not in {"", "/"}:
        raise ValueError("Base URL must be an origin without a path prefix")
    return f"{parsed.scheme}://{parsed.netloc}"


def _call_api(
    url: str,
    api_key: str,
    timeout: float,
    payload: dict | None = None,
    opener=urlopen,
) -> tuple[str, float, bytes]:
    headers = {"Accept": "application/json"}
    data = None
    method = "GET"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = Request(url, data=data, headers=headers, method=method)
    started = perf_counter()
    try:
        with opener(request, timeout=timeout) as response:
            body = response.read()
            status = str(response.status)
    except HTTPError as exc:
        status = str(exc.code)
        body = b""
    except (URLError, TimeoutError, OSError) as exc:
        status = f"error:{type(exc).__name__}"
        body = b""
    return status, perf_counter() - started, body


def _measure(
    name: str,
    url: str,
    api_key: str,
    iterations: int,
    timeout: float,
    payload: dict | None = None,
    opener=urlopen,
) -> tuple[dict, bytes]:
    samples = []
    last_body = b""
    for _ in range(iterations):
        status, duration, body = _call_api(url, api_key, timeout, payload, opener)
        samples.append((status, duration))
        if status == "200":
            last_body = body
    return summarize_samples(name, samples), last_body


def run_benchmark(
    base_url: str,
    api_key: str,
    iterations: int,
    timeout: float,
    project_id: str | None = None,
    question: str | None = None,
    opener=urlopen,
) -> dict:
    target = _safe_target(base_url)
    if iterations < 1 or iterations > 100:
        raise ValueError("Iterations must be between 1 and 100")
    if (project_id is None) != (question is None):
        raise ValueError("Provide both project ID and question for a RAG benchmark")
    if question is not None and not question.strip():
        raise ValueError("RAG benchmark question must contain non-whitespace text")

    root = target
    results = []
    result, _ = _measure("health", f"{root}/api/v1/health", api_key, iterations, timeout, opener=opener)
    results.append(result)
    result, _ = _measure("readiness", f"{root}/api/v1/ready", api_key, iterations, timeout, opener=opener)
    results.append(result)
    model_result, model_body = _measure(
        "model_catalog", f"{root}/v1/models", api_key, iterations, timeout, opener=opener
    )
    results.append(model_result)

    selected_model = None
    if project_id is not None and question is not None:
        if not model_body:
            raise ValueError("Could not read the authenticated model catalog for a RAG benchmark")
        models = json.loads(model_body).get("data", [])
        selected_model = next(
            (item["id"] for item in models if item["id"].endswith(f"-{project_id}")),
            None,
        )
        if selected_model is None:
            raise ValueError("The requested project has no OpenAI-compatible model")
        result, _ = _measure(
            "project_rag_chat",
            f"{root}/v1/chat/completions",
            api_key,
            iterations,
            timeout,
            payload={
                "model": selected_model,
                "messages": [{"role": "user", "content": question}],
                "stream": False,
            },
            opener=opener,
        )
        results.append(result)

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "target": target,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "iterations_per_endpoint": iterations,
        "project_id": project_id,
        "project_model": selected_model,
        "endpoints": results,
        "privacy": "API key, question text, and response content are excluded from this report.",
    }


def format_markdown(report: dict) -> str:
    lines = [
        "# Local AI API performance report",
        "",
        f"- Generated (UTC): {report['generated_at_utc']}",
        f"- Target: `{report['target']}`",
        f"- Runtime: Python {report['python']} on `{report['platform']}`",
        f"- Iterations per endpoint: {report['iterations_per_endpoint']}",
    ]
    if report.get("project_id"):
        lines.extend(
            [
                f"- Project ID: `{report['project_id']}`",
                f"- Project model: `{report['project_model']}`",
            ]
        )
    lines.extend(
        [
            "",
            "| Endpoint | Successes | Status counts | p50 ms | p95 ms | Mean ms |",
            "|---|---:|---|---:|---:|---:|",
        ]
    )
    for item in report["endpoints"]:
        latency = item["latency_ms"] or {}
        status_counts = ", ".join(f"{key}: {value}" for key, value in item["statuses"].items())
        lines.append(
            f"| {item['name']} | {item['successes']}/{item['iterations']} | {status_counts} "
            f"| {latency.get('p50', 'n/a')} | {latency.get('p95', 'n/a')} "
            f"| {latency.get('mean', 'n/a')} |"
        )
    lines.extend(["", report["privacy"], ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--iterations", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--project-id")
    parser.add_argument("--question")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    api_key = os.environ.get("LOCAL_AI_API_KEY", "")
    report = run_benchmark(
        args.base_url,
        api_key,
        args.iterations,
        args.timeout,
        project_id=args.project_id,
        question=args.question,
    )
    content = json.dumps(report, indent=2) if args.format == "json" else format_markdown(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")
    else:
        print(content)


if __name__ == "__main__":
    main()
