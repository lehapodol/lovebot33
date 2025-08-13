from aiogram import Router, F
from aiogram.filters import Command
from aiogram.filters.command import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from ..config import Config
from ..db.session import get_sessionmaker
from ..db.models import User
from ..states.admin_photos import AdminPhotoFlow

router = Router()

def is_admin(user_id: int, cfg: Config) -> bool:
    return user_id in cfg.ADMIN_IDS

@router.message(Command("setphoto"))
async def cmd_setphoto(m: Message, command: CommandObject, state: FSMContext):
    cfg = Config.from_env()
    if not is_admin(m.from_user.id, cfg):
        await m.answer("Недостаточно прав.")
        return

    args = (command.args or "").strip() if command else ""
    if not args or not args.isdigit():
        await m.answer("Использование: /setphoto <user_id>\nПример: /setphoto 900001\nПосле команды пришлите фото одним сообщением.")
        return

    target_id = int(args)
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        user = await s.get(User, target_id)
        if not user:
            await m.answer(f"Пользователь id={target_id} не найден.")
            return

    await state.set_state(AdminPhotoFlow.waiting_photo)
    await state.update_data(target_id=target_id)
    await m.answer(f"Ок. Жду фото для пользователя id={target_id}. Пришлите одним сообщением.")

@router.message(AdminPhotoFlow.waiting_photo, F.photo)
async def receive_photo(m: Message, state: FSMContext):
    cfg = Config.from_env()
    data = await state.get_data()
    target_id = int(data.get("target_id", 0))
    if not target_id:
        await m.answer("Сессия назначения фото не найдена. Начните заново: /setphoto <user_id>")
        await state.clear()
        return

    # Берём самое большое превью
    file_id = m.photo[-1].file_id

    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        user = await s.get(User, target_id)
        if not user:
            await m.answer(f"Пользователь id={target_id} не найден.")
            await state.clear()
            return
        user.photo_file_id = file_id
        await s.commit()

    await m.answer(f"Готово! Фото сохранено для пользователя id={target_id}.")
    await state.clear()

@router.message(AdminPhotoFlow.waiting_photo)
async def expect_photo(m: Message, state: FSMContext):
    await m.answer("Пожалуйста, пришлите фото одним сообщением (не документ). Или /cancel для отмены.")

@router.message(Command("clearphoto"))
async def cmd_clearphoto(m: Message, command: CommandObject):
    cfg = Config.from_env()
    if not is_admin(m.from_user.id, cfg):
        await m.answer("Недостаточно прав.")
        return

    args = (command.args or "").strip() if command else ""
    if not args or not args.isdigit():
        await m.answer("Использование: /clearphoto <user_id>\nПример: /clearphoto 900001")
        return

    target_id = int(args)
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        user = await s.get(User, target_id)
        if not user:
            await m.answer(f"Пользователь id={target_id} не найден.")
            return
        user.photo_file_id = None
        await s.commit()

    await m.answer(f"Фото очищено у пользователя id={target_id}.")

@router.message(Command("photoinfo"))
async def cmd_photoinfo(m: Message, command: CommandObject):
    cfg = Config.from_env()
    if not is_admin(m.from_user.id, cfg):
        await m.answer("Недостаточно прав.")
        return

    args = (command.args or "").strip() if command else ""
    if not args or not args.isdigit():
        await m.answer("Использование: /photoinfo <user_id>\nПример: /photoinfo 900001")
        return

    target_id = int(args)
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        user = await s.get(User, target_id)
        if not user:
            await m.answer(f"Пользователь id={target_id} не найден.")
            return
        await m.answer(f"id={user.id}, name={user.name}, photo_file_id={user.photo_file_id!r}")
