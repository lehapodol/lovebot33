import os
from dataclasses import dataclass
from typing import List

@dataclass
class Config:
    BOT_TOKEN: str
    DATABASE_URL: str
    ADMIN_IDS: List[int]

    @staticmethod
    def from_env() -> "Config":
        admin_ids_raw = os.getenv("ADMIN_IDS", "").strip()
        admin_ids: List[int] = []
        if admin_ids_raw:
            for part in admin_ids_raw.replace(";", ",").split(","):
                part = part.strip()
                if part:
                    try:
                        admin_ids.append(int(part))
                    except ValueError:
                        pass

        return Config(
            BOT_TOKEN=os.getenv("BOT_TOKEN", ""),
            DATABASE_URL=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bot.db"),
            ADMIN_IDS=admin_ids,
        )
