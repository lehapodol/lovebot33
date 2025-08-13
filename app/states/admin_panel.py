from aiogram.fsm.state import State, StatesGroup

class AdminPanel(StatesGroup):
    waiting_search = State()
