from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Deal, Review
from app.deps import DB, Auth
from app.schemas.dto import ReviewIn, ReviewOut
from app.services import rating, salebot
from app.services.repo import require_user

router = APIRouter(prefix="/reviews", tags=["reviews"], dependencies=[Auth])


@router.post("", response_model=ReviewOut)
async def create_review(body: ReviewIn, session: AsyncSession = DB) -> ReviewOut:
    deal = await session.get(Deal, body.deal_id)
    if deal is None:
        raise HTTPException(404, "deal not found")
    if deal.status != "completed":
        raise HTTPException(400, "deal not completed")

    from_user = await require_user(session, body.from_max_id)
    to_user = await require_user(session, body.to_max_id)

    if from_user.id not in (deal.client_id, deal.contractor_id) or to_user.id not in (
        deal.client_id,
        deal.contractor_id,
    ) or from_user.id == to_user.id:
        raise HTTPException(400, "reviewer/target must be the two deal participants")

    review = Review(
        deal_id=deal.id,
        from_user_id=from_user.id,
        to_user_id=to_user.id,
        to_role=body.to_role,
        stars=body.stars,
        comment=body.comment,
    )
    session.add(review)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(409, "review already submitted for this deal")

    rc = await rating.recompute(session, to_user.id, body.to_role)

    stars_text = "⭐" * body.stars
    score_text = f"\nТекущий рейтинг: {rc.score}" if rc.score is not None else ""
    note = (
        f"📝 Вам оставили отзыв: {stars_text}\n"
        f"Роль: {body.to_role}"
        f"{score_text}"
    )
    await salebot.send_message(to_user.max_user_id, note)

    return ReviewOut(new_score=rc.score)
