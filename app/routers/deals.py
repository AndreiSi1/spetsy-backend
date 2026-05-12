from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Deal, Request, User
from app.deps import DB, Auth
from app.schemas.dto import DealIn, DealOut, Ok
from app.services import rating, salebot
from app.services.repo import upsert_user

router = APIRouter(prefix="/deals", tags=["deals"], dependencies=[Auth])


@router.post("", response_model=DealOut)
async def create_deal(body: DealIn, session: AsyncSession = DB) -> DealOut:
    req = await session.get(Request, body.request_id)
    if req is None:
        raise HTTPException(404, "request not found")
    client = await upsert_user(session, body.client_max_id)
    contractor = await upsert_user(session, body.contractor_max_id)
    deal = Deal(
        request_id=req.id,
        client_id=client.id,
        contractor_id=contractor.id,
        status="active",
    )
    session.add(deal)
    req.status = "in_progress"
    await session.flush()
    return DealOut(deal_id=deal.id)


@router.patch("/{deal_id}/complete", response_model=Ok)
@router.post("/{deal_id}/complete", response_model=Ok, include_in_schema=False)
async def complete_deal(deal_id: int, session: AsyncSession = DB) -> Ok:
    deal = await session.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(404, "deal not found")
    deal.status = "completed"
    deal.completed_at = datetime.now(timezone.utc)

    req = await session.get(Request, deal.request_id)
    if req is not None:
        req.status = "done"
    await session.flush()

    await rating.recompute(session, deal.client_id, "client")
    await rating.recompute(session, deal.contractor_id, "contractor")

    client = await session.get(User, deal.client_id)
    contractor = await session.get(User, deal.contractor_id)
    msg = f"✅ Сделка #{deal.id} завершена. Пожалуйста, оставьте отзыв второй стороне."
    if client:
        await salebot.send_message(client.max_user_id, msg)
    if contractor:
        await salebot.send_message(contractor.max_user_id, msg)
    return Ok()
