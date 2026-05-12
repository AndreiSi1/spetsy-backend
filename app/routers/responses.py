from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Request, Response, User
from app.deps import DB, Auth
from app.schemas.dto import ResponseIn, ResponseOut
from app.services import rating, salebot
from app.services.repo import upsert_user

router = APIRouter(prefix="/responses", tags=["responses"], dependencies=[Auth])


@router.post("", response_model=ResponseOut)
async def create_response(body: ResponseIn, session: AsyncSession = DB) -> ResponseOut:
    req = await session.get(Request, body.request_id)
    if req is None:
        raise HTTPException(404, "request not found")

    responder = await upsert_user(session, body.responder_max_id)
    if responder.id == req.author_id:
        raise HTTPException(400, "cannot respond to own request")

    resp = Response(request_id=req.id, responder_id=responder.id)
    session.add(resp)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(409, "already responded")

    await rating.recompute(session, responder.id, "contractor")

    author = await session.get(User, req.author_id)
    notify_text = (
        f"🔔 Новый отклик на вашу заявку #{req.id}\n"
        f"От: {responder.full_name or responder.username or responder.max_user_id}"
    )
    await salebot.send_message(author.max_user_id, notify_text)
    return ResponseOut(response_id=resp.id, notify_text=notify_text)
