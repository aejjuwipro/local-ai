"""Small Prometheus text exposition implemented with the Python standard library."""

from collections import Counter
from threading import Lock

_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0)
_LOCK = Lock()

_HTTP_REQUESTS: Counter[tuple[str, str, str]] = Counter()
_HTTP_DURATIONS: dict[tuple[str, str], list] = {}
_RAG_RUNS: Counter[str] = Counter()
_RAG_DURATIONS: dict[str, list] = {}
_DOCUMENT_INGESTIONS: Counter[str] = Counter()


def _empty_histogram() -> list:
    return [0, 0.0, [0 for _ in _BUCKETS]]


def _observe(histograms: dict, key, duration_seconds: float) -> None:
    histogram = histograms.setdefault(key, _empty_histogram())
    histogram[0] += 1
    histogram[1] += max(0.0, duration_seconds)
    for index, bound in enumerate(_BUCKETS):
        if duration_seconds <= bound:
            histogram[2][index] += 1
            break


def record_http_request(method: str, route: str, status: int, duration_seconds: float) -> None:
    """Record a request using route templates; raw unmatched paths are never labels."""
    safe_method = method.upper()[:12]
    safe_route = route if route.startswith("/") else "unmatched"
    status_code = str(status)
    with _LOCK:
        _HTTP_REQUESTS[(safe_method, safe_route, status_code)] += 1
        _observe(_HTTP_DURATIONS, (safe_method, safe_route), duration_seconds)


def record_rag_run(outcome: str, duration_seconds: float) -> None:
    if outcome not in {"answered", "abstained", "failed"}:
        outcome = "failed"
    with _LOCK:
        _RAG_RUNS[outcome] += 1
        _observe(_RAG_DURATIONS, outcome, duration_seconds)


def record_document_ingestion(status: str) -> None:
    normalized = status if status in {"indexed", "failed"} else "failed"
    with _LOCK:
        _DOCUMENT_INGESTIONS[normalized] += 1


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def _labels(names: tuple[str, ...], values: tuple[str, ...]) -> str:
    if not names:
        return ""
    rendered = ",".join(
        f'{name}="{_escape_label(value)}"' for name, value in zip(names, values, strict=True)
    )
    return "{" + rendered + "}"


def _render_counter(name: str, help_text: str, label_names: tuple[str, ...], values: dict) -> list[str]:
    lines = [f"# HELP {name} {help_text}", f"# TYPE {name} counter"]
    for labels, value in sorted(values.items()):
        lines.append(f"{name}{_labels(label_names, labels)} {value}")
    return lines


def _render_histogram(
    name: str,
    help_text: str,
    label_names: tuple[str, ...],
    values: dict,
) -> list[str]:
    lines = [f"# HELP {name} {help_text}", f"# TYPE {name} histogram"]
    for labels, (count, total, bucket_counts) in sorted(values.items()):
        cumulative = 0
        for index, bound in enumerate(_BUCKETS):
            cumulative += bucket_counts[index]
            bucket_labels = _labels(label_names + ("le",), labels + (str(bound),))
            lines.append(f"{name}_bucket{bucket_labels} {cumulative}")
        infinite_labels = _labels(label_names + ("le",), labels + ("+Inf",))
        lines.append(f"{name}_bucket{infinite_labels} {count}")
        lines.append(f"{name}_sum{_labels(label_names, labels)} {total:.9g}")
        lines.append(f"{name}_count{_labels(label_names, labels)} {count}")
    return lines


def render_metrics() -> bytes:
    """Render Prometheus text format without exposing keys, prompts, IDs, or file names."""
    with _LOCK:
        requests = dict(_HTTP_REQUESTS)
        request_durations = {key: [value[0], value[1], value[2][:]] for key, value in _HTTP_DURATIONS.items()}
        rag_runs = dict(_RAG_RUNS)
        rag_durations = {key: [value[0], value[1], value[2][:]] for key, value in _RAG_DURATIONS.items()}
        ingestions = dict(_DOCUMENT_INGESTIONS)

    lines: list[str] = []
    lines += _render_counter(
        "local_ai_http_requests_total",
        "HTTP requests observed by the Local AI API.",
        ("method", "route", "status"),
        requests,
    )
    lines += _render_histogram(
        "local_ai_http_request_duration_seconds",
        "HTTP request duration in seconds.",
        ("method", "route"),
        request_durations,
    )
    lines += _render_counter(
        "local_ai_project_rag_runs_total",
        "Project RAG workflow runs by bounded outcome.",
        ("outcome",),
        {(key,): value for key, value in rag_runs.items()},
    )
    lines += _render_histogram(
        "local_ai_project_rag_duration_seconds",
        "Project RAG workflow duration in seconds.",
        ("outcome",),
        {(key,): value for key, value in rag_durations.items()},
    )
    lines += _render_counter(
        "local_ai_document_ingestions_total",
        "Project document ingestion outcomes.",
        ("status",),
        {(key,): value for key, value in ingestions.items()},
    )
    return ("\n".join(lines) + "\n").encode("utf-8")
