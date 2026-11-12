from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="Local AI API",
    description="Local document ingestion and retrieval-augmented chat.",
    version="0.1.0",
)
app.include_router(router, prefix="/api/v1")
