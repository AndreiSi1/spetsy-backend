from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User


async def get_user_by_max_id(session: AsyncSession, max_user_id: str) -> User | None:
    return (
        await session.execute(select(User).where(User.max_user_id == max_user_id))
    ).scalar_one_or_none()


async def upsert_user(
    session: AsyncSession,
    max_user_id: str,
    username: str | None = None,
    full_name: str | None = None,
) -> User:
    user = await get_user_by_max_id(session, max_user_id)
    if user is None:
        user = User(max_user_id=max_user_id, username=username, full_name=full_name)
        session.add(user)
        await session.flush()
    else:
        if username is not None:
            user.username = username
        if full_name is not None:
            user.full_name = full_name
    return user


async def require_user(session: AsyncSession, max_user_id: str) -> User:
    user = await get_user_by_max_id(session, max_user_id)
    if user is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail=f"user {max_user_id} not found")
    return user
