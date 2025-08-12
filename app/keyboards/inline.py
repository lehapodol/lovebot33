from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

def candidate_inline_kb(candidate_id: int) -> InlineKeyboardMarkup:
    ikb = InlineKeyboardBuilder()
    ikb.button(text="❤️ Лайк", callback_data=f"like:{candidate_id}")
    ikb.button(text="➡️ Дальше", callback_data=f"skip")
    ikb.button(text="🚫 Блок", callback_data=f"block:{candidate_id}")
    ikb.adjust(2,1)
    return ikb.as_markup()

def match_kb(match_id: int) -> InlineKeyboardMarkup:
    ikb = InlineKeyboardBuilder()
    ikb.button(text="💬 Начать чат", callback_data=f"startchat:{match_id}")
    ikb.button(text="❌ Отклонить", callback_data=f"declinematch:{match_id}")
    return ikb.as_markup()
