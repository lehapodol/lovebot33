from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder

def main_menu_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.button(text="🔎 Поиск")
    kb.button(text="👤 Профиль")
    kb.button(text="⚙️ Настройки")
    kb.adjust(2,1)
    return kb.as_markup(resize_keyboard=True)

def genders_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    for g in ["Мужчина", "Женщина", "Другое"]:
        kb.button(text=g)
    kb.adjust(3)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)

def seek_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    for s in ["Мужчин", "Женщин", "Любых"]:
        kb.button(text=s)
    kb.adjust(3)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)

def yes_no_kb(text_yes="Да", text_no="Нет") -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.button(text=text_yes)
    kb.button(text=text_no)
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)

def chatting_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.button(text="❌ Завершить чат (/end)")
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True)
