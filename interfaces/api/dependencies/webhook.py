from fastapi import Header, HTTPException, status

from core.config import get_settings


def verify_execution_webhook(x_execution_token: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if x_execution_token is None or x_execution_token != settings.execution_webhook_secret:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook token")
