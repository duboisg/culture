from secrets import compare_digest
from typing import Annotated

from fastapi import Header, HTTPException, status

from app.config import get_settings


def _authorize(provided: str | None, expected: str) -> None:
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API authentication is not configured",
        )
    if provided is None or not compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )


def require_api_key(
    x_api_key: Annotated[str | None, Header()] = None,
) -> None:
    _authorize(x_api_key, get_settings().culture_api_key)


def require_admin_api_key(
    x_admin_api_key: Annotated[str | None, Header()] = None,
) -> None:
    _authorize(x_admin_api_key, get_settings().culture_admin_api_key)
