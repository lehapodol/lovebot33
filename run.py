import asyncio
import logging
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from app.config import Config
from app.logger import setup_logging
from app.db.session import ensure_tables
from app.routers import setup_routers
from app.middlewares.throttling import ThrottlingMiddleware

async def main():
    load_dotenv()
    setup_logging()
    cfg = Config.from_env()
    if not cfg.BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set in .env")

    await ensure_tables(cfg.DATABASE_URL)

    bot = Bot(cfg.BOT_TOKEN)
    dp = Dispatcher()
    dp.message.middleware(ThrottlingMiddleware(rate_limit=1.0))  # 1 msg/sec basic throttle
    setup_routers(dp, cfg)

    logging.getLogger("run").info("Bot is starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
