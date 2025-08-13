from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select, func
from datetime import datetime, timedelta

from ..config import Config
from ..db.session import get_sessionmaker
from ..db.models import User

router = Router()
# роутер целиком только для админов
router.message.filter(lambda m: m.from_user and m.from_user.id in Config.from_env().ADMIN_IDS)
print("[admin_stats] router loaded")

def sessionmaker():
    return get_sessionmaker(Config.from_env().DATABASE_URL)

@router.message(Command("stats"))
async def stats(m: Message):
    Session = sessionmaker()
    async with Session() as s:
        total = (await s.execute(select(func.count()).select_from(User))).scalar_one()
        active = (await s.execute(select(func.count()).select_from(User).where(User.is_active == True))).scalar_one()
        banned = (await s.execute(select(func.count()).select_from(User).where(User.is_active == False))).scalar_one()
        with_photo = (await s.execute(select(func.count()).select_from(User).where(User.photo_file_id.is_not(None)))).scalar_one()
        without_photo = total - with_photo

        # работаем с наивным UTC (колонка у тебя TIMESTAMP WITHOUT TIME ZONE)
        now = datetime.utcnow()
        last24 = now - timedelta(hours=24)
        today_start = datetime(now.year, now.month, now.day)

        last24_new = (await s.execute(select(func.count()).select_from(User).where(User.created_at >= last24))).scalar_one()
        today_new  = (await s.execute(select(func.count()).select_from(User).where(User.created_at >= today_start))).scalar_one()

    text = (
        "<b>Статистика</b>\n"
        f"Всего пользователей: <b>{total}</b>\n"
        f"Активные: <b>{active}</b> • Заблокированные: <b>{banned}</b>\n"
        f"С фото: <b>{with_photo}</b> • Без фото: <b>{without_photo}</b>\n"
        f"Новые за 24ч: <b>{last24_new}</b>\n"
        f"Новые сегодня: <b>{today_new}</b>\n"
    )
    await m.answer(text, parse_mode="HTML")
