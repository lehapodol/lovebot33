from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from ..db.session import get_sessionmaker
from ..config import Config
from ..services.matching import next_candidate_for
from ..keyboards.inline import candidate_inline_kb

router = Router()

@router.message(Command("search") | F.text == "🔎 Поиск")
async def search(m: Message):
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        cand, liked_me = await next_candidate_for(s, m.from_user.id)
        if not cand:
            await m.answer("Пока подходящих анкет нет. Попробуйте позже или ослабьте фильтры в /settings.")
            return
        caption = f"👤 <b>{cand.name}</b>, {cand.age}\n{cand.city or ''}\n\n{cand.bio or ''}"
        if liked_me:
            caption += "\n\n💡 Этому человеку вы уже понравились!"
        if cand.photo_file_id:
            await m.answer_photo(cand.photo_file_id, caption=caption, parse_mode="HTML",
                                 reply_markup=candidate_inline_kb(cand.id))
        else:
            await m.answer(caption, parse_mode="HTML", reply_markup=candidate_inline_kb(cand.id))

@router.message(F.text == "➡️ Дальше")
async def ignored_button(m: Message):
    # Inline-only; ignore text variant
    pass
