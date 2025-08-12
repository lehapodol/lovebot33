from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from ..db.session import get_sessionmaker
from ..config import Config
from ..keyboards.reply import main_menu_kb
from ..db.models import User

router = Router()

@router.message(Command("profile") )
async def profile(m: Message):
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        u = await s.get(User, m.from_user.id)
        if not u:
            await m.answer("Профиль не найден. Нажмите /start для регистрации.")
            return
        text = (f"👤 <b>{u.name}</b>, {u.age}\n"
                f"Пол: {u.gender}\n"
                f"Ищу: {u.seek}\n"
                f"Город: {u.city or '—'}\n"
                f"О себе: {u.bio or '—'}\n"
                f"Фильтры: {u.search_min_age}-{u.search_max_age} лет"
                + ("; только мой город" if u.only_my_city else ""))
        if u.photo_file_id:
            await m.answer_photo(u.photo_file_id, caption=text, parse_mode="HTML", reply_markup=main_menu_kb())
        else:
            await m.answer(text, parse_mode="HTML", reply_markup=main_menu_kb())
