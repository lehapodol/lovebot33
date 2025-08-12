import os
from dataclasses import dataclass

@dataclass
class Config:
    BOT_TOKEN: str
    DATABASE_URL: str

    @staticmethod
    def from_env() -> "Config":
        return Config(
            BOT_TOKEN=os.getenv("BOT_TOKEN", ""),
            DATABASE_URL=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bot.db"),
        )
