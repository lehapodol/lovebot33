from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from ..db.session import get_sessionmaker
from ..config import Config
from ..db.models import User

router = Router()

@router.message(Command("settings"))
@router.message(F.text == "⚙️ Настройки")
@router.message(F.text.lower().in_({"настройки", "settings"}))
async def settings(m: Message):
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        u = await s.get(User, m.from_user.id)
        if not u:
            await m.answer("Профиль не найден. Нажмите /start для регистрации.")
            return

        text = ("Настройки фильтров:\n"
                f"Возраст: {u.search_min_age}-{u.search_max_age}\n"
                f"Только мой город: {'Да' if u.only_my_city else 'Нет'}\n\n"
                "Отправьте в чат:\n"
                "<code>возраст 20-30</code>\n"
                "<code>город только</code> или <code>город любой</code>")
        await m.answer(text, parse_mode="HTML")

@router.message(F.text.regexp(r"^возраст\s+(\d{1,2})-(\d{1,2})$").as_("match"))
async def set_age_range(m: Message, match):
    min_a = int(match.group(1)); max_a = int(match.group(2))
    if min_a < 18 or max_a < min_a or max_a > 100:
        await m.answer("Пожалуйста, укажите адекватный диапазон: 18–100.")
        return
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        u = await s.get(User, m.from_user.id)
        if not u:
            return
        u.search_min_age = min_a
        u.search_max_age = max_a
        await s.commit()
    await m.answer(f"Ок! Диапазон обновлён: {min_a}-{max_a}")

@router.message(F.text.lower().in_({"город только", "город любой"}))
async def set_city_filter(m: Message):
    only = (m.text.lower() == "город только")
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        u = await s.get(User, m.from_user.id)
        if not u:
            return
        u.only_my_city = only
        await s.commit()
    await m.answer("Фильтр по городу обновлён.")
