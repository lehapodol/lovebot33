# Upgrade Pack 1 — Модерация (жалобы, бан/разбан)

Что добавлено:
- «🚩 Пожаловаться» на анкете.
- Пользователь вводит причину, создаётся запись `reports`.
- Уведомление админам (`ADMIN_IDS` из .env) с кнопками «🔒 Забанить» / «✅ Разбанить».
- Бан = `is_active=False`, профиль исключается из поиска.

Установка:
1) Распакуйте архив поверх проекта:
   ```bash
   unzip -o dating-bot-upgrade1-moderation.zip -d /root/dating-bot-advanced/
   ```
2) Добавьте в `.env`:
   ```
   ADMIN_IDS=123456789,987654321
   ```
3) Перезапустите:
   ```bash
   systemctl restart dating-bot.service
   ```
