# app/routers/referrals.py
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from aiogram import Router, types, F
from aiogram.filters import Command, CommandStart
from sqlalchemy import select, func, update

from app.db.models import User

# Пытаемся корректно получить фабрику async-сессий как в проекте
try:
    # чаще всего она в app.db.session: async_session_maker() или async_session()
    from app.db import session as db_session
except Exception:
    db_session = None


@asynccontextmanager
async def get_session():
    """
    Унифицированный доступ к async Session проекта.
    Поддерживает варианты:
      - db_session.async_session_maker()
      - db_session.async_session()   (если так сделано в проекте)
    """
    if db_session:
        if hasattr(db_session, "async_session_maker"):
            async with db_session.async_session_maker() as s:
                yield s
                return
        if hasattr(db_session, "async_session"):
            async with db_session.async_session() as s:
                yield s
                return
    raise RuntimeError("Async session factory not found in app.db.session")


router = Router(name="referrals")


# =========================
#  /invite — выдаёт ссылку
# =========================
@router.message(Command("invite"))
async def invite(m: types.Message):
    me = await m.bot.get_me()
    username = me.username or "your_bot"
    ref_link = f"https://t.me/{username}?start=ref{m.from_user.id}"
    kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="Открыть ссылку", url=ref_link)],
        [types.InlineKeyboardButton(text="Мои рефералы", callback_data="ref:stats")],
    ])
    await m.answer(
        "Приглашай друзей и получай бонусы!\n"
        f"Твоя реферальная ссылка:\n{ref_link}",
        reply_markup=kb
    )


# =========================
#  /ref — показывает количество рефералов
# =========================
@router.message(Command("ref"))
async def ref_stats_cmd(m: types.Message):
    await _send_ref_stats(m)


@router.callback_query(F.data == "ref:stats")
async def ref_stats_cb(c: types.CallbackQuery):
    await _send_ref_stats(c.message)
    await c.answer()


async def _send_ref_stats(msg: types.Message):
    async with get_session() as s:
        count = (await s.execute(
            select(func.count()).select_from(User).where(User.referrer_id == msg.from_user.id)
        )).scalar_one()
    await msg.answer(f"Твоих рефералов: {count}")


# ==================================================================
#  Обработка deep-link старта /start ref<id>
#  Ставит referrer_id пользователю (если ещё не стоит и не self-ref)
# ==================================================================
@router.message(CommandStart(deep_link=True))
async def start_with_ref(m: types.Message):
    """
    Пример ожидаемого текста: "/start ref123456789"
    """
    if not m.text:
        return

    parts = m.text.split(maxsplit=1)
    if len(parts) < 2:
        return

    payload = parts[1].strip()
    if not payload.startswith("ref"):
        return

    # вытащим целочисленный id после "ref"
    try:
        ref_id = int(payload[3:])
    except ValueError:
        return

    user_id = m.from_user.id
    if ref_id == user_id:
        # Сам себя реферить нельзя
        await m.answer("Нельзя указывать себя как реферера 🙂")
        return

    async with get_session() as s:
        # Проверим, существует ли реферер
        ref_exists = (await s.execute(select(func.count()).select_from(User).where(User.id == ref_id))).scalar_one()
        if not ref_exists:
            # если реферера ещё нет в базе — просто пропустим (ничего не ставим)
            await m.answer("Добро пожаловать!")
            return

        # Узнаем, есть ли текущий пользователь
        u: Optional[User] = await s.get(User, user_id)

        if u is None:
            # Пользователя ещё нет — возможно, его создаёт твой основной /start.
            # Чтобы не ломать твой поток регистрации, просто ничего не делаем —
            # реферера можно будет проставить позже, когда пользователь сохранится.
            await m.answer("Добро пожаловать!")
            return

        # Если referrer уже стоит — второй раз не проставляем
        if u.referrer_id:
            await m.answer("Добро пожаловать!")
            return

        # Проставляем referrer_id пользователю и инкрементим referrals_count у реферера
        await s.execute(
            update(User)
            .where(User.id == user_id)
            .values(referrer_id=ref_id)
        )
        await s.execute(
            update(User)
            .where(User.id == ref_id)
            .values(referrals_count=User.referrals_count + 1)
        )
        await s.commit()

    await m.answer("Реферальная привязка успешно установлена. Добро пожаловать!")
