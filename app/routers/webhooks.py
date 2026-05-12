import hmac
import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status

from app.config import settings

log = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/max/{secret}")
async def max_webhook(secret: str, request: Request) -> dict[str, str]:
    if not settings.max_webhook_secret:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "webhook not configured")
    if not hmac.compare_digest(secret, settings.max_webhook_secret):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "bad secret")

    try:
        update: dict[str, Any] = await request.json()
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid json")

    await _dispatch(update)
    return {"status": "ok"}


async def _dispatch(update: dict[str, Any]) -> None:
    update_type = update.get("update_type") or next(
        (k for k in ("message_created", "message_callback", "bot_started", "bot_added", "bot_removed") if k in update),
        "unknown",
    )
    log.info("max update: %s", update_type)
    # TODO: route to handlers (commands, callbacks) once bot scenarios are defined
