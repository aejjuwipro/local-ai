import hmac

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings

bearer_scheme = HTTPBearer(auto_error=False)


async def require_api_key(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> None:
    configured_key = get_settings().local_ai_api_key
    if configured_key is None or not configured_key.get_secret_value():
        raise HTTPException(status_code=503, detail="Set LOCAL_AI_API_KEY before using protected API routes")
    if credentials is None or not hmac.compare_digest(
        credentials.credentials,
        configured_key.get_secret_value(),
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing bearer API key",
            headers={"WWW-Authenticate": "Bearer"},
        )
