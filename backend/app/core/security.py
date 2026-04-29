from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings

_bearer_scheme = HTTPBearer()


async def verify_admin_token(credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme)) -> str:
    if credentials.credentials != settings.ADMIN_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin token",
        )
    return credentials.credentials
