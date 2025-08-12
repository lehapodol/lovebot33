from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import Block

class BlockRepo:
    def __init__(self, session: AsyncSession):
        self.s = session

    async def get(self, blocker: int, blocked: int) -> Optional[Block]:
        return (await self.s.execute(
            select(Block).where(and_(Block.blocker_id == blocker, Block.blocked_id == blocked))
        )).scalar_one_or_none()

    async def create_if_not_exists(self, blocker: int, blocked: int) -> Block:
        b = await self.get(blocker, blocked)
        if b:
            return b
        b = Block(blocker_id=blocker, blocked_id=blocked)
        self.s.add(b)
        await self.s.commit()
        return b
