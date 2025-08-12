from aiogram.fsm.state import State, StatesGroup

class Reg(StatesGroup):
    name = State()
    age = State()
    gender = State()
    seek = State()
    city = State()
    bio = State()
    photo = State()
