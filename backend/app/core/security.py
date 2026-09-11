"""Simple API-key authentication for write/admin endpoints."""
from fastapi import Header, HTTPException, status

from app.core.config import get_settings


async def require_admin_key(x_api_key: str = Header(...)) -> None:
    """FastAPI dependency: rejects requests without the correct admin API key."""
    settings = get_settings()
    if x_api_key != settings.admin_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key.")
