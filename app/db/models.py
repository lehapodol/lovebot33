from typing import Optional
import enum
from datetime import datetime
from sqlalchemy import BigInteger, String, Integer, Boolean, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base

class Gender(str, enum.Enum):
    male = "Мужчина"
    female = "Женщина"
    other = "Другое"

class Seek(str, enum.Enum):
    male = "Мужчин"
    female = "Женщин"
    any = "Любых"

class User(Base):
    __tablename__ = "users"
    # ВНИМАНИЕ: это вставка ВНУТРЬ класса User (где у тебя уже есть id, username и т.п.)
from typing import Optional
# ...

# уже есть:
# id: Mapped[int] = mapped_column(BigInteger, primary_key=True)

# НОВОЕ (добавь рядом с остальными колонками):
referrer_id: Mapped[Optional[int]] = mapped_column(
    BigInteger, ForeignKey("users.id"), nullable=True
)
referrals_count: Mapped[int] = mapped_column(
    Integer, nullable=False, default=0, server_default="0"
)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)  # Telegram user_id
    referrer_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=True)
    referrals_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    username: Mapped[str | None] = mapped_column(String, nullable=True)
    name: Mapped[str] = mapped_column(String(64))
    age: Mapped[int] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String(16))
    seek: Mapped[str] = mapped_column(String(16))
    city: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bio: Mapped[str | None] = mapped_column(String(512), nullable=True)
    photo_file_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    only_my_city: Mapped[bool] = mapped_column(Boolean, default=False)
    search_min_age: Mapped[int] = mapped_column(Integer, default=18)
    search_max_age: Mapped[int] = mapped_column(Integer, default=100)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


    # кто пригласил этого пользователя
referrer_id: Mapped[Optional[int]] = mapped_column(
    BigInteger, ForeignKey("users.id"), nullable=True
)

# сколько людей пригласил сам пользователь
referrals_count: Mapped[int] = mapped_column(
    Integer, nullable=False, default=0, server_default="0"
)


class Like(Base):
    __tablename__ = "likes"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    from_user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    to_user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    __table_args__ = (UniqueConstraint("from_user_id", "to_user_id", name="uix_like_from_to"),)

class Block(Base):
    __tablename__ = "blocks"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    blocker_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    blocked_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    __table_args__ = (UniqueConstraint("blocker_id", "blocked_id", name="uix_block_pair"),)

class Match(Base):
    __tablename__ = "matches"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    user1_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    user2_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    is_active_chat: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    last_activity: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    __table_args__ = (UniqueConstraint("user1_id", "user2_id", name="uix_match_pair"),)

class ReportStatus(str, enum.Enum):
    open = "open"
    closed = "closed"

class Report(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    reporter_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    reported_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(16), default=ReportStatus.open.value)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
