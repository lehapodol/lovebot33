from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

from ..states.registration import Reg
from ..keyboards.reply import main_menu_kb
from ..config import Config
from ..db.session import get_sessionmaker
from ..db.models import User

router = Router()

@router.message(CommandStart())
async def start(m: Message, state: FSMContext):
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        u = await s.get(User, m.from_user.id)
        if u:
            await m.answer("С возвращением! Готовы продолжать знакомиться? 🙂", reply_markup=main_menu_kb())
            return

    await state.set_state(Reg.name)
    await m.answer(
        "Привет! Это бот для знакомств. Давай заполним профиль.\n\nКак тебя зовут?",
        reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Отмена")]], resize_keyboard=True)
    )
