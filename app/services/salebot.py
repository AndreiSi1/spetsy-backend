import logging

import httpx

from app.config import settings

log = logging.getLogger(__name__)


async def send_message(client_id: str, message: str) -> bool:
    """Send a message to a salebot client by client_id (== max_user_id stored in our DB).

    Returns True on success, False otherwise. Failures are logged but never raised —
    a notification failure must not break the main flow (response creation etc.).
    """
    if not settings.salebot_api_key:
        log.warning("SALEBOT_API_KEY is empty — skipping notification to %s", client_id)
        return False

    url = f"{settings.salebot_base}/api/{settings.salebot_api_key}/message"
    payload = {"client_id": str(client_id), "message": message}

    try:
        async with httpx.AsyncClient(timeout=10.0) as http:
            r = await http.post(url, json=payload)
        if r.status_code >= 400:
            log.warning("salebot /message %s: %s", r.status_code, r.text[:200])
            return False
        return True
    except httpx.HTTPError as e:
        log.warning("salebot /message error: %s", e)
        return False


async def callback(client_id: str, message: str = "", resume_bot: bool = False) -> bool:
    """Trigger a bot scenario for a client (silent — client won't see `message`).
    Useful to advance salebot funnel from backend events (e.g., deal completed).
    """
    if not settings.salebot_api_key:
        return False

    url = f"{settings.salebot_base}/api/{settings.salebot_api_key}/callback"
    payload: dict = {"client_id": str(client_id), "message": message}
    if resume_bot:
        payload["resume_bot"] = True

    try:
        async with httpx.AsyncClient(timeout=10.0) as http:
            r = await http.post(url, json=payload)
        return r.status_code < 400
    except httpx.HTTPError as e:
        log.warning("salebot /callback error: %s", e)
        return False
