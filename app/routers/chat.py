from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select
from ..config import Config
from ..db.session import get_sessionmaker
from ..db.models import Match

router = Router()

def _partner_id(match: Match, uid: int) -> int:
    return match.user2_id if match.user1_id == uid else match.user1_id

@router.message(Command("end"))
@router.message(F.text == "❌ Завершить чат")
async def end_chat(m: Message):
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    uid = m.from_user.id
    async with Session() as s:
        q = select(Match).where((Match.is_active_chat == True) & ((Match.user1_id == uid) | (Match.user2_id == uid)))
        res = await s.execute(q)
        match = res.scalar_one_or_none()
        if not match:
            await m.answer("У вас сейчас нет активного чата.")
            return
        match.is_active_chat = False
        await s.commit()
        pid = _partner_id(match, uid)
    await m.answer("Чат завершён. Вернёмся в меню. Наберите /search или /settings.")
    try:
        await m.bot.send_message(pid, "Собеседник завершил чат.")
    except Exception:
        pass

# Текст в активном чате, НО не команды (команды начинаются со '/')
@router.message(F.text)
async def relay_text_in_chat(m: Message):
    # Пропускаем команды — пусть их обрабатывают другие роутеры
    if m.text and m.text.startswith("/"):
        return
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    uid = m.from_user.id
    async with Session() as s:
        q = select(Match).where((Match.is_active_chat == True) & ((Match.user1_id == uid) | (Match.user2_id == uid)))
        res = await s.execute(q)
        match = res.scalar_one_or_none()
    if not match:
        return
    pid = _partner_id(match, uid)
    try:
        await m.send_copy(pid)
    except Exception:
        await m.bot.send_message(pid, "Получено сообщение, которое я не смог переслать.")

# Медиа в активном чате
@router.message(F.content_type.in_({"photo","sticker","voice","video","document","audio","animation"}))
async def relay_media_in_chat(m: Message):
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    uid = m.from_user.id
    async with Session() as s:
        q = select(Match).where((Match.is_active_chat == True) & ((Match.user1_id == uid) | (Match.user2_id == uid)))
        res = await s.execute(q)
        match = res.scalar_one_or_none()
    if not match:
        return
    pid = _partner_id(match, uid)
    try:
        await m.send_copy(pid)
    except Exception:
        await m.bot.send_message(pid, "Получено сообщение, которое я не смог переслать.")
