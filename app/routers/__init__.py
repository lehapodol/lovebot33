from aiogram import Dispatcher
from ..config import Config
from .start import router as start_router
from .registration import router as reg_router
from .profile import router as profile_router
from .search import router as search_router
from .settings import router as settings_router
from .callbacks import router as cb_router
from .chat import router as chat_router

def setup_routers(dp: Dispatcher, cfg: Config):
    dp.include_router(start_router)
    dp.include_router(reg_router)
    dp.include_router(profile_router)
    dp.include_router(search_router)
    dp.include_router(settings_router)
    dp.include_router(cb_router)
    dp.include_router(chat_router)
