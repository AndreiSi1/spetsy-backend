from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Deal, RatingCache, Request, Response, Review

MIN_REVIEWS_FOR_SCORE = 3


def compute_score(avg_stars: float, completed_deals: int, published_requests: int, responses_cnt: int) -> float:
    stars_part = 0.7 * ((avg_stars - 1) / 4 * 100) if avg_stars else 0.0
    activity = 2 * completed_deals + published_requests + 0.5 * responses_cnt
    activity_part = 0.3 * min(100.0, activity)
    return round(stars_part + activity_part, 1)


async def recompute(session: AsyncSession, user_id: int, role: str) -> RatingCache:
    reviews_q = select(
        func.coalesce(func.avg(Review.stars), 0.0),
        func.count(Review.id),
    ).where(Review.to_user_id == user_id, Review.to_role == role)
    avg_stars, reviews_count = (await session.execute(reviews_q)).one()

    if role == "client":
        completed_q = select(func.count(Deal.id)).where(
            Deal.client_id == user_id, Deal.status == "completed"
        )
        responses_q = select(func.count()).select_from(
            select(1).where(False).subquery()
        )
        responses_cnt = 0
    else:
        completed_q = select(func.count(Deal.id)).where(
            Deal.contractor_id == user_id, Deal.status == "completed"
        )
        responses_cnt = (
            await session.execute(select(func.count(Response.id)).where(Response.responder_id == user_id))
        ).scalar_one()

    completed_deals = (await session.execute(completed_q)).scalar_one()

    published_requests = (
        await session.execute(
            select(func.count(Request.id)).where(Request.author_id == user_id, Request.role == role)
        )
    ).scalar_one()

    avg_stars = float(avg_stars or 0.0)
    score = (
        compute_score(avg_stars, completed_deals, published_requests, responses_cnt)
        if reviews_count >= MIN_REVIEWS_FOR_SCORE
        else None
    )

    cache = await session.get(RatingCache, (user_id, role))
    if cache is None:
        cache = RatingCache(user_id=user_id, role=role)
        session.add(cache)
    cache.avg_stars = round(avg_stars, 2)
    cache.reviews_count = reviews_count
    cache.completed_deals = completed_deals
    cache.published_requests = published_requests
    cache.responses_cnt = responses_cnt
    cache.score = score
    await session.flush()
    return cache


async def get_or_empty(session: AsyncSession, user_id: int, role: str) -> RatingCache:
    cache = await session.get(RatingCache, (user_id, role))
    if cache is None:
        cache = RatingCache(
            user_id=user_id,
            role=role,
            avg_stars=0.0,
            reviews_count=0,
            completed_deals=0,
            published_requests=0,
            responses_cnt=0,
            score=None,
        )
    return cache
