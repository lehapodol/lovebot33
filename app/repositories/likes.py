from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import Like

class LikeRepo:
    def __init__(self, session: AsyncSession):
        self.s = session

    async def get(self, from_user: int, to_user: int) -> Optional[Like]:
        return (await self.s.execute(
            select(Like).where(and_(Like.from_user_id == from_user, Like.to_user_id == to_user))
        )).scalar_one_or_none()

    async def create_if_not_exists(self, from_user: int, to_user: int) -> Like:
        lk = await self.get(from_user, to_user)
        if lk:
            return lk
        lk = Like(from_user_id=from_user, to_user_id=to_user)
        self.s.add(lk)
        await self.s.commit()
        return lk
