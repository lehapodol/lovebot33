from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from ..db.session import get_sessionmaker
from ..config import Config
from ..db.models import User

router = Router()

@router.message(Command("profile"))
@router.message(F.text == "👤 Мой профиль")
@router.message(F.text.lower().in_({"профиль", "my profile"}))
async def my_profile(m: Message):
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        u = await s.get(User, m.from_user.id)
        if not u:
            await m.answer("Профиль не найден. Нажмите /start для регистрации.")
            return
        text = (f"👤 <b>{u.name}</b>, {u.age}\n"
                f"{u.city or ''}\n\n"
                f"{u.bio or ''}\n\n"
                f"Фильтры: возраст {u.search_min_age}-{u.search_max_age}, "
                f"только мой город: {'Да' if u.only_my_city else 'Нет'}")
        if getattr(u, "photo_file_id", None):
            await m.answer_photo(u.photo_file_id, caption=text, parse_mode="HTML")
        else:
            await m.answer(text, parse_mode="HTML")
