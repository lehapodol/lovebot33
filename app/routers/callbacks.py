from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram import Bot
from sqlalchemy import and_, select
from ..db.session import get_sessionmaker
from ..config import Config
from ..db.models import Like, Block, Match, User
from ..keyboards.inline import match_kb
from .search import search

router = Router()

@router.callback_query(F.data == "skip")
async def on_skip(cq: CallbackQuery):
    await cq.answer("Ищем следующего…", show_alert=False)
    await search(cq.message)

@router.callback_query(F.data.startswith("block:"))
async def on_block(cq: CallbackQuery):
    target_id = int(cq.data.split(":")[1])
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        exists = (await s.execute(
            select(Block).where(and_(Block.blocker_id == cq.from_user.id, Block.blocked_id == target_id))
        )).scalar_one_or_none()
        if not exists:
            s.add(Block(blocker_id=cq.from_user.id, blocked_id=target_id))
        await s.commit()
    await cq.answer("Пользователь заблокирован.")
    await search(cq.message)

@router.callback_query(F.data.startswith("like:"))
async def on_like(cq: CallbackQuery, bot: Bot):
    target_id = int(cq.data.split(":")[1])
    me_id = cq.from_user.id
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)

    async with Session() as s:
        already = (await s.execute(
            select(Like).where(and_(Like.from_user_id == me_id, Like.to_user_id == target_id))
        )).scalar_one_or_none()
        if not already:
            s.add(Like(from_user_id=me_id, to_user_id=target_id))

        back = (await s.execute(
            select(Like).where(and_(Like.from_user_id == target_id, Like.to_user_id == me_id))
        )).scalar_one_or_none()

        if back:
            mt = (await s.execute(
                select(Match).where(
                    (Match.user1_id == min(me_id, target_id)) & (Match.user2_id == max(me_id, target_id))
                )
            )).scalar_one_or_none()
            if not mt:
                mt = Match(user1_id=min(me_id, target_id), user2_id=max(me_id, target_id), is_active_chat=False)
                s.add(mt)
                await s.flush()
            match_id = mt.id

            me = await s.get(User, me_id)
            them = await s.get(User, target_id)
            await s.commit()

            def card(u: User) -> str:
                return f"Совпадение! 🎉\n\n👤 <b>{u.name}</b>, {u.age}\n{u.city or ''}\n\n{u.bio or ''}"

            if me.photo_file_id:
                await bot.send_photo(target_id, me.photo_file_id, caption=card(me), parse_mode="HTML",
                                     reply_markup=match_kb(match_id))
            else:
                await bot.send_message(target_id, card(me), parse_mode="HTML", reply_markup=match_kb(match_id))

            if them.photo_file_id:
                await bot.send_photo(me_id, them.photo_file_id, caption=card(them), parse_mode="HTML",
                                     reply_markup=match_kb(match_id))
            else:
                await bot.send_message(me_id, card(them), parse_mode="HTML", reply_markup=match_kb(match_id))

            await cq.answer("Совпадение! Мы написали вам обоим.")
            return
        else:
            await s.commit()

    await cq.answer("Лайк отправлен!")
    await search(cq.message)

@router.callback_query(F.data.startswith("startchat:"))
async def start_chat(cq: CallbackQuery):
    match_id = int(cq.data.split(":")[1])
    uid = cq.from_user.id
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        mt = await s.get(Match, match_id)
        if not mt:
            await cq.answer("Матч не найден.", show_alert=True)
            return
        if uid not in (mt.user1_id, mt.user2_id):
            await cq.answer("Это не ваш матч.", show_alert=True)
            return
        mt.is_active_chat = True
        await s.commit()
    await cq.message.answer("Чат открыт! Пишите сообщения — я буду пересылать вашему собеседнику.\n"
                            "Чтобы закончить, нажмите /end")
    await cq.answer()

@router.callback_query(F.data.startswith("declinematch:"))
async def decline_match(cq: CallbackQuery):
    match_id = int(cq.data.split(":")[1])
    uid = cq.from_user.id
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        mt = await s.get(Match, match_id)
        if mt and uid in (mt.user1_id, mt.user2_id):
            await s.delete(mt)
            await s.commit()
    await cq.answer("Матч удалён.")
    await cq.message.edit_reply_markup(reply_markup=None)
