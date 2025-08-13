from aiogram import Dispatcher
from .referrals import router as referrals_router
from ..config import Config


from .start import router as start_router
from .registration import router as reg_router
from .profile import router as profile_router
from .search import router as search_router
from .settings import router as settings_router
from .callbacks import router as cb_router
from .report import router as report_router
from .admin_photos import router as admin_photos_router
from .admin_panel import router as admin_panel_router
from .admin_stats import router as admin_stats_router
from .chat import router as chat_router

def setup_routers(dp: Dispatcher, cfg: Config):
    def setup_routers(dp, cfg):
    dp.include_router(referrals_router)   # <= добавить первой строкой
    # далее — как у тебя уже есть:
    # dp.include_router(start_router)
    # dp.include_router(search_router)
    # dp.include_router(admin_router)
    # ...

    dp.include_router(start_router)
    
    dp.include_router(referrals_router)dp.include_router(reg_router)
    dp.include_router(profile_router)
    dp.include_router(search_router)
    dp.include_router(settings_router)
    dp.include_router(cb_router)
    dp.include_router(report_router)
    dp.include_router(admin_photos_router)  # фото-команды раньше чата
    dp.include_router(admin_panel_router)
    dp.include_router(admin_stats_router)
    dp.include_router(chat_router)
