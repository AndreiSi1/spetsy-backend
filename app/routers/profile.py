from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Review
from app.deps import DB, Auth
from app.schemas.dto import ProfileOut, RatingView, ReviewView
from app.services import cards, rating
from app.services.repo import require_user

router = APIRouter(prefix="/profile", tags=["profile"], dependencies=[Auth])


def _view(rc) -> RatingView:
    return RatingView(
        score=rc.score,
        avg_stars=round(rc.avg_stars or 0.0, 2),
        reviews_count=rc.reviews_count or 0,
        completed_deals=rc.completed_deals or 0,
        published_requests=rc.published_requests or 0,
        is_newbie=(rc.reviews_count or 0) < rating.MIN_REVIEWS_FOR_SCORE,
    )


@router.get("/{max_user_id}", response_model=ProfileOut)
async def get_profile(max_user_id: str, session: AsyncSession = DB) -> ProfileOut:
    user = await require_user(session, max_user_id)
    as_client = await rating.get_or_empty(session, user.id, "client")
    as_contractor = await rating.get_or_empty(session, user.id, "contractor")

    last = (
        (
            await session.execute(
                select(Review)
                .where(Review.to_user_id == user.id)
                .order_by(Review.created_at.desc())
                .limit(3)
            )
        )
        .scalars()
        .all()
    )

    text = cards.render_profile(user, as_client, as_contractor, list(last))

    return ProfileOut(
        max_user_id=user.max_user_id,
        full_name=user.full_name,
        as_client=_view(as_client),
        as_contractor=_view(as_contractor),
        last_reviews=[
            ReviewView(
                stars=r.stars,
                comment=r.comment,
                to_role=r.to_role,
                created_at=r.created_at.isoformat() if r.created_at else "",
            )
            for r in last
        ],
        profile_text=text,
    )
