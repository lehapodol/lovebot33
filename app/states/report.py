from aiogram.fsm.state import State, StatesGroup

class ReportFlow(StatesGroup):
    waiting_reason = State()
