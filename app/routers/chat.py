from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import and_, select
from ..db.session import get_sessionmaker
from ..config import Config
from ..db.models import Match
from ..services.relay import relay_message

router = Router()

@router.message(Command("end") | F.text.startswith("❌ Завершить чат"))
async def end_chat(m: Message):
    uid = m.from_user.id
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        mt = (await s.execute(
            select(Match).where(
                (Match.is_active_chat == True) & ((Match.user1_id == uid) | (Match.user2_id == uid))
            )
        )).scalar_one_or_none()
        if not mt:
            await m.answer("У вас нет активных чатов.")
            return
        mt.is_active_chat = False
        await s.commit()
        other = mt.user2_id if mt.user1_id == uid else mt.user1_id
    await m.answer("Вы завершили чат. Возвращайтесь к поиску: /search")
    try:
        await m.bot.send_message(other, "Собеседник завершил чат. Вы можете продолжить поиск: /search")
    except Exception:
        pass

@router.message(F.text | F.photo | F.sticker | F.voice | F.video | F.document)
async def relay_if_chatting(m: Message):
    uid = m.from_user.id
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        mt = (await s.execute(
            select(Match).where(
                (Match.is_active_chat == True) & ((Match.user1_id == uid) | (Match.user2_id == uid))
            )
        )).scalar_one_or_none()
        if not mt:
            return  # not in chat
        peer_id = mt.user2_id if mt.user1_id == uid else mt.user1_id

    try:
        await relay_message(m.bot, peer_id, m)
    except Exception:
        await m.answer("Не удалось отправить сообщение собеседнику.")
