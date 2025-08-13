from __future__ import annotations

from aiogram import Router, types
from aiogram.filters import CommandStart
from aiogram.filters.command import CommandObject
from sqlalchemy import select

try:
    from app.db.session import async_session_maker
except Exception:
    async_session_maker = None

from app.db.models import User

router = Router(name="start")

INVITER_BONUS_COINS = 10
INVITEE_BONUS_COINS = 5

@router.message(CommandStart())
async def start(m: types.Message, command: CommandObject | None = None):
    # Ensure user exists
    if async_session_maker is None:
        await m.answer("Привет!")
        return

    deep_arg = (command.args or "").strip() if command else ""

    async with async_session_maker() as s:
        # Load or create user
        u = await s.get(User, m.from_user.id)
        if not u:
            u = User(id=m.from_user.id,
                     username=m.from_user.username,
                     name=(m.from_user.full_name or m.from_user.first_name))
            s.add(u)
            await s.flush()

        # Handle referral only once (if user has no referrer yet)
        if deep_arg.startswith("ref") and u.referrer_id is None:
            try:
                ref_id = int(deep_arg.removeprefix("ref"))
            except ValueError:
                ref_id = None

            if ref_id and ref_id != u.id:
                inviter = await s.get(User, ref_id)
                if inviter:
                    # set referrer for invitee
                    u.referrer_id = inviter.id
                    # bonuses
                    inviter.referrals_count = (inviter.referrals_count or 0) + 1
                    inviter.coins = (inviter.coins or 0) + INVITER_BONUS_COINS
                    u.coins = (u.coins or 0) + INVITEE_BONUS_COINS
                    await s.flush()

        await s.commit()

    await m.answer("Добро пожаловать! Используй /invite, чтобы пригласить друзей и получить бонусы 🪙")
