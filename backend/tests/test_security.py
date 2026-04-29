import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core.config import settings
from app.core.security import verify_admin_token


@pytest.mark.asyncio
async def test_verify_admin_token_positive():
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=settings.ADMIN_TOKEN)
    result = await verify_admin_token(creds)
    assert result == settings.ADMIN_TOKEN


@pytest.mark.asyncio
async def test_verify_admin_token_negative():
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="wrong-token")
    with pytest.raises(HTTPException) as exc:
        await verify_admin_token(creds)
    assert exc.value.status_code == 401
    assert "Invalid admin token" in str(exc.value.detail)

