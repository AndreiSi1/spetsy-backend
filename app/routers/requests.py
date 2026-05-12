from fastapi import APIRouter, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Request
from app.deps import DB, Auth
from app.schemas.dto import CardOut, ChannelMsgIn, Ok, RequestIn, RequestOut
from app.services import cards, rating
from app.services.repo import upsert_user

router = APIRouter(prefix="/requests", tags=["requests"], dependencies=[Auth])


@router.post("", response_model=RequestOut)
async def create_request(body: RequestIn, session: AsyncSession = DB) -> RequestOut:
    author = await upsert_user(session, body.max_user_id)
    req = Request(author_id=author.id, role=body.role, payload=body.payload, status="open")
    session.add(req)
    await session.flush()
    await rating.recompute(session, author.id, body.role)
    author_rating = await rating.get_or_empty(session, author.id, body.role)
    card_text = cards.render_request_card(req, author, author_rating)
    return RequestOut(request_id=req.id, card_text=card_text)


@router.patch("/{request_id}/channel_msg", response_model=Ok)
@router.post("/{request_id}/channel_msg", response_model=Ok, include_in_schema=False)
async def set_channel_msg(request_id: int, body: ChannelMsgIn, session: AsyncSession = DB) -> Ok:
    req = await session.get(Request, request_id)
    if req is None:
        raise HTTPException(404, "request not found")
    req.channel_msg_id = body.channel_msg_id
    return Ok()


@router.get("/{request_id}/card", response_model=CardOut)
async def get_card(request_id: int, session: AsyncSession = DB) -> CardOut:
    req = await session.get(Request, request_id)
    if req is None:
        raise HTTPException(404, "request not found")
    from app.db.models import User

    author = await session.get(User, req.author_id)
    author_rating = await rating.get_or_empty(session, author.id, req.role)
    return CardOut(card_text=cards.render_request_card(req, author, author_rating))
