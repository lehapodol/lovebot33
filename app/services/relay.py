from aiogram import Bot
from aiogram.types import Message

async def relay_message(bot: Bot, peer_id: int, src: Message):
    # Copy message as-is to peer
    await bot.copy_message(chat_id=peer_id, from_chat_id=src.chat.id, message_id=src.message_id)
