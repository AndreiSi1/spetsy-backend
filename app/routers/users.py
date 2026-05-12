from fastapi import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import DB, Auth
from app.schemas.dto import UserUpsertIn, UserUpsertOut
from app.services.repo import upsert_user

router = APIRouter(prefix="/users", tags=["users"], dependencies=[Auth])


@router.post("/upsert", response_model=UserUpsertOut)
async def users_upsert(body: UserUpsertIn, session: AsyncSession = DB) -> UserUpsertOut:
    user = await upsert_user(session, body.max_user_id, body.username, body.full_name)
    return UserUpsertOut(user_id=user.id)
