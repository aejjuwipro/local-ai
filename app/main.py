import hmac
from time import perf_counter

from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse, Response

from app.api.openai_compat import router as openai_router
from app.api.projects import router as projects_router
from app.api.routes import router
from app.core.config import get_settings
from app.observability.metrics import record_http_request, render_metrics

app = FastAPI(
    title="Local AI API",
    description="Local document ingestion and retrieval-augmented chat.",
    version="0.1.0",
)
app.include_router(router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(openai_router, prefix="/v1")


@app.get("/metrics", include_in_schema=False)
def metrics_endpoint() -> Response:
    return Response(
        content=render_metrics(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


@app.middleware("http")
async def require_local_api_key(request: Request, call_next):
    path = request.url.path
    public_paths = {"/api/v1/health", "/api/v1/ready"}
    protected = path == "/metrics" or path.startswith("/v1/") or (
        path.startswith("/api/v1/") and path not in public_paths
    )
    if not protected:
        return await call_next(request)

    configured_key = get_settings().local_ai_api_key
    if configured_key is None or not configured_key.get_secret_value():
        return JSONResponse(
            status_code=503,
            content={"detail": "Set LOCAL_AI_API_KEY before using protected API routes"},
        )

    authorization = request.headers.get("authorization", "")
    provided_key = authorization[7:] if authorization.startswith("Bearer ") else ""
    if not hmac.compare_digest(provided_key, configured_key.get_secret_value()):
        return JSONResponse(
            status_code=401,
            content={"detail": "Invalid or missing bearer API key"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return await call_next(request)


@app.middleware("http")
async def observe_http_requests(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)

    started = perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        route_template = getattr(route, "path", "unmatched")
        record_http_request(
            request.method,
            route_template,
            status_code,
            perf_counter() - started,
        )
