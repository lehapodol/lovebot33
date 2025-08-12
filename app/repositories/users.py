from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import User

class UserRepo:
    def __init__(self, session: AsyncSession):
        self.s = session

    async def get(self, user_id: int) -> Optional[User]:
        return await self.s.get(User, user_id)

    async def upsert(self, u: User):
        # add for insert or update (idempotent by PK)
        self.s.add(u)
        await self.s.commit()

    async def random_candidates(self, me: User, limit: int = 20):
        stmt = (
            select(User)
            .where(User.id != me.id)
            .where(User.is_active == True)
            .where(User.age.between(me.search_min_age, me.search_max_age))
        )
        if me.only_my_city and me.city:
            stmt = stmt.where(User.city == me.city)
        stmt = stmt.order_by(func.random()).limit(limit)
        res = (await self.s.execute(stmt)).scalars().all()
        return res
