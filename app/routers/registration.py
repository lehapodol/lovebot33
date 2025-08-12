from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from ..states.registration import Reg
from ..keyboards.reply import genders_kb, seek_kb, main_menu_kb
from ..db.session import get_sessionmaker
from ..config import Config
from ..db.models import User

router = Router()

@router.message(F.text.lower() == "отмена")
async def cancel(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("Ок, отменил. Вернуться к меню: /start", reply_markup=main_menu_kb())

@router.message(Reg.name)
async def reg_name(m: Message, state: FSMContext):
    text = (m.text or "").strip()
    if not text or len(text) > 64:
        await m.answer("Имя должно быть от 1 до 64 символов. Введите снова.")
        return
    await state.update_data(name=text)
    await state.set_state(Reg.age)
    await m.answer("Сколько тебе лет? (18–100)")

@router.message(Reg.age)
async def reg_age(m: Message, state: FSMContext):
    if not m.text or not m.text.isdigit():
        await m.answer("Укажи возраст числом.")
        return
    age = int(m.text)
    if age < 18 or age > 100:
        await m.answer("Возраст должен быть в диапазоне 18–100.")
        return
    await state.update_data(age=age)
    await state.set_state(Reg.gender)
    await m.answer("Выбери свой пол:", reply_markup=genders_kb())

@router.message(Reg.gender)
async def reg_gender(m: Message, state: FSMContext):
    g = (m.text or "").strip()
    if g not in ["Мужчина", "Женщина", "Другое"]:
        await m.answer("Пожалуйста, выберите вариант с клавиатуры.", reply_markup=genders_kb())
        return
    await state.update_data(gender=g)
    await state.set_state(Reg.seek)
    await m.answer("Кого ищешь?", reply_markup=seek_kb())

@router.message(Reg.seek)
async def reg_seek(m: Message, state: FSMContext):
    s = (m.text or "").strip()
    if s not in ["Мужчин", "Женщин", "Любых"]:
        await m.answer("Выберите вариант с клавиатуры.", reply_markup=seek_kb())
        return
    await state.update_data(seek=s)
    await state.set_state(Reg.city)
    await m.answer("Из какого ты города? (можно пропустить «Отмена»)")

@router.message(Reg.city)
async def reg_city(m: Message, state: FSMContext):
    city = None if (m.text and m.text.lower() == "отмена") else (m.text or "").strip()
    if city and len(city) > 64:
        await m.answer("Слишком длинное название города. Введите короче или нажмите «Отмена».")
        return
    await state.update_data(city=city)
    await state.set_state(Reg.bio)
    await m.answer("Расскажи о себе (до 500 символов). Можно пропустить «Отмена».")

@router.message(Reg.bio)
async def reg_bio(m: Message, state: FSMContext):
    bio = None if (m.text and m.text.lower() == "отмена") else (m.text or "").strip()
    if bio and len(bio) > 500:
        await m.answer("Слишком длинно. До 500 символов, пожалуйста.")
        return
    await state.update_data(bio=bio)
    await state.set_state(Reg.photo)
    await m.answer("Пришли свою фотографию (как фото), либо нажми «Отмена» для пропуска.")

@router.message(Reg.photo, F.photo)
async def reg_photo(m: Message, state: FSMContext):
    file_id = m.photo[-1].file_id if m.photo else None
    await finish_registration(m, state, file_id)

@router.message(Reg.photo)
async def reg_photo_skip(m: Message, state: FSMContext):
    await finish_registration(m, state, None)

async def finish_registration(m: Message, state: FSMContext, photo_file_id: str | None):
    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    data = await state.get_data()
    async with Session() as s:
        u = User(
            id=m.from_user.id,
            username=m.from_user.username,
            name=data["name"],
            age=data["age"],
            gender=data["gender"],
            seek=data["seek"],
            city=data.get("city"),
            bio=data.get("bio"),
            photo_file_id=photo_file_id,
            search_min_age=18,
            search_max_age=100,
            only_my_city=False,
            is_active=True
        )
        s.add(u)
        await s.commit()
    await state.clear()
    await m.answer("Профиль сохранён! Можем начинать поиск. Нажми «🔎 Поиск».", reply_markup=main_menu_kb())
