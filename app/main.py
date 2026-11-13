import hmac

from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse

from app.api.openai_compat import router as openai_router
from app.api.projects import router as projects_router
from app.api.routes import router
from app.core.config import get_settings

app = FastAPI(
    title="Local AI API",
    description="Local document ingestion and retrieval-augmented chat.",
    version="0.1.0",
)
app.include_router(router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(openai_router, prefix="/v1")


@app.middleware("http")
async def require_local_api_key(request: Request, call_next):
    path = request.url.path
    public_paths = {"/api/v1/health", "/api/v1/ready"}
    protected = path.startswith("/v1/") or (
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
