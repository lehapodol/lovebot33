# Dating Bot (Advanced, aiogram v3 + SQLite)

Production-style structure with routers, services, repositories, and middlewares.

## Features
- Onboarding profile (name, age, gender, who you seek, city, bio, photo).
- Search by filters: gender compatibility, age range, optional city-only.
- Like / Skip / Block flow.
- Auto-match when both liked.
- Safe chat relayed via bot (no username/phone reveal) until both want.
- Commands: `/start`, `/profile`, `/search`, `/settings`, `/end`.

## Quick Start (Ubuntu / Debian)
```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
cd ~
python3 -m venv .venv
source .venv/bin/activate
# unzip repo to ~/dating-bot-advanced and cd into it
pip install -r requirements.txt
cp .env.example .env
# edit .env and set BOT_TOKEN (and optionally DATABASE_URL)
python run.py
```

Open your bot in Telegram and send `/start`.

### Run as a systemd service
1) Edit `systemd/dating-bot.service` (replace `USERNAME` with your Linux user home).  
2) Install and enable:
```bash
sudo cp systemd/dating-bot.service /etc/systemd/system/dating-bot.service
sudo systemctl daemon-reload
sudo systemctl enable --now dating-bot.service
journalctl -u dating-bot.service -f
```

### Docker (optional)
```bash
docker build -t dating-bot .
docker run --name dating-bot --env-file .env -v $(pwd)/data:/app/data --restart=always -d dating-bot
```

## Project Structure
```
dating-bot-advanced/
  run.py
  app/
    config.py
    logger.py
    states/registration.py
    db/{base.py, models.py, session.py, __init__.py}
    repositories/{users.py, likes.py, blocks.py, matches.py, __init__.py}
    services/{matching.py, relay.py, __init__.py}
    keyboards/{reply.py, inline.py, __init__.py}
    middlewares/throttling.py
    routers/{start.py, registration.py, profile.py, search.py, settings.py, callbacks.py, chat.py, __init__.py}
  systemd/dating-bot.service
  Dockerfile
  docker-compose.yml
  requirements.txt
  .env.example
  README.md
```

## Notes
- Default DB is SQLite `bot.db` in working directory.
- For Postgres, set `DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db` and add `asyncpg` to requirements.
- Throttling middleware included for basic spam protection.
