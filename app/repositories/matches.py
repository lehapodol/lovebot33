from typing import Optional, Tuple
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import Match

class MatchRepo:
    def __init__(self, session: AsyncSession):
        self.s = session

    async def get_pair(self, u1: int, u2: int) -> Optional[Match]:
        a, b = sorted([u1, u2])
        return (await self.s.execute(
            select(Match).where(and_(Match.user1_id == a, Match.user2_id == b))
        )).scalar_one_or_none()

    async def create_pair_if_absent(self, u1: int, u2: int) -> Match:
        mt = await self.get_pair(u1, u2)
        if mt:
            return mt
        a, b = sorted([u1, u2])
        mt = Match(user1_id=a, user2_id=b, is_active_chat=False)
        self.s.add(mt)
        await self.s.commit()
        return mt

    async def get_active_for(self, uid: int) -> Optional[Match]:
        return (await self.s.execute(
            select(Match).where(and_(Match.is_active_chat == True,
                                     (Match.user1_id == uid) | (Match.user2_id == uid)))
        )).scalar_one_or_none()
