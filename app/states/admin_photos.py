from aiogram.fsm.state import State, StatesGroup

class AdminPhotoFlow(StatesGroup):
    waiting_photo = State()
