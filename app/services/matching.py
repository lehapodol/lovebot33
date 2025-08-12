from typing import Tuple, Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import User, Like, Block, Match, Seek, Gender
from ..repositories.users import UserRepo

def _ok_seek(seek: str, target_gender: str) -> bool:
    if seek == Seek.any.value: return True
    if seek == Seek.male.value and target_gender == Gender.male.value: return True
    if seek == Seek.female.value and target_gender == Gender.female.value: return True
    return False

async def compatible(u: User, v: User) -> bool:
    return _ok_seek(u.seek, v.gender) and _ok_seek(v.seek, u.gender)

async def next_candidate_for(s: AsyncSession, user_id: int) -> Tuple[Optional[User], bool]:
    me = await s.get(User, user_id)
    if not me:
        return None, False

    # Exclusion sets
    liked_stmt = select(Like.to_user_id).where(Like.from_user_id == user_id)
    blocked_stmt = select(Block.blocked_id).where(Block.blocker_id == user_id)
    mt1 = select(Match.user1_id).where(Match.user2_id == user_id)
    mt2 = select(Match.user2_id).where(Match.user1_id == user_id)

    repo = UserRepo(s)
    candidates = await repo.random_candidates(me, limit=30)

    # Filter out excluded
    excluded_ids = set([r[0] for r in await s.execute(liked_stmt)])
    excluded_ids |= set([r[0] for r in await s.execute(blocked_stmt)])
    excluded_ids |= set([r[0] for r in await s.execute(mt1)])
    excluded_ids |= set([r[0] for r in await s.execute(mt2)])

    for cand in candidates:
        if cand.id in excluded_ids:
            continue
        if await compatible(me, cand):
            # Did they like me already?
            liked_me = (await s.execute(
                select(Like).where(and_(Like.from_user_id == cand.id, Like.to_user_id == user_id))
            )).scalar_one_or_none()
            return cand, bool(liked_me)

    return None, False
