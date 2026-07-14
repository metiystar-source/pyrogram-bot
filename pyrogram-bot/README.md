# 🤖 Pyrogram Professional Bot

A production-ready Telegram bot built with Pyrogram v2, featuring Clean Architecture, role-based access control, middleware system, and Persian (Farsi) UI.

## ✨ Features

- **Clean Architecture** — modular, testable, maintainable
- **Role-based access control** — Owner / Admin / User / Banned
- **Middleware system** — logging, authentication, rate limiting
- **Custom filters** — admin, owner, role-based
- **Structured logging** — with structlog + rich
- **PostgreSQL database** — async with SQLAlchemy 2.0 + asyncpg
- **Persian UI** — all messages in Farsi
- **Docker-ready** — multi-stage build + docker-compose
- **Graceful shutdown** — SIGINT/SIGTERM handling

## 🏗️ Architecture

```
bot/
├── core/           # Config, database, logger, bot factory
├── models/         # SQLAlchemy models (User, ...)
├── repositories/   # Data access layer
├── services/       # Business logic (UserService, AuthService)
├── handlers/       # Pyrogram handlers
│   ├── command/    # /start, /help, /admin, /ping
│   ├── callback/   # Inline button callbacks
│   └── message/    # Message handlers (echo, welcome)
├── middleware/     # Logging, Auth, RateLimit
├── filters/        # Custom Pyrogram filters
├── keyboards/      # Inline & reply keyboards
├── i18n/           # Persian messages
└── utils/          # Helpers
```

## 🚀 Quick Start

### 1. Setup

```bash
# Clone and install
pip install -r requirements.txt

# Copy and edit environment
cp .env.example .env
# Edit .env with your bot token, API ID, API hash, etc.
```

### 2. Get Telegram credentials

- **Bot Token**: Talk to [@BotFather](https://t.me/BotFather) → `/newbot`
- **API ID & Hash**: Go to [my.telegram.org](https://my.telegram.org) → API Development Tools

### 3. Run with Docker (recommended)

```bash
docker-compose up -d
```

### 4. Run without Docker

```bash
# Make sure PostgreSQL is running
# Then:
python -m bot.main
```

## 📋 Commands

### User Commands

| Command | Description |
|---------|-------------|
| `/start` | شروع کار با ربات |
| `/help` | نمایش راهنما |
| `/menu` | نمایش منوی اصلی |
| `/profile` | مشاهده پروفایل |
| `/ping` | تست سرعت پاسخ |

### Admin Commands (admins only)

| Command | Description |
|---------|-------------|
| `/admin` | پنل ادمین |
| `/stats` | آمار ربات |
| `/promote @username` | ارتقای کاربر به ادمین |
| `/demote @username` | تنزل ادمین |
| `/ban @username` | مسدود کردن کاربر |
| `/unban @username` | رفع مسدودیت |

## 🧩 Extending the Bot

### Add a new command

1. Create `bot/handlers/command/mycommand.py`:

```python
from pyrogram import Client, filters
from pyrogram.types import Message
from bot.handlers.command.base import BaseCommandHandler
from bot.models.user import User

class MyCommand(BaseCommandHandler):
    command = 'mycommand'
    description = 'توضیحات دستور'

    async def handle(self, client: Client, message: Message, user: User) -> None:
        await message.reply('سلام!')

def register(app: Client) -> None:
    handler = MyCommand()
    @app.on_message(filters.command('mycommand') & filters.private)
    async def _wrapper(client, message):
        await handler.execute(client, message)
```

2. Register in `bot/core/bot.py`:

```python
from bot.handlers.command import mycommand
mycommand.register(app)
```

### Add a new middleware

1. Create `bot/middleware/mymiddleware.py`:

```python
from pyrogram import Client
from pyrogram.types import Message, CallbackQuery
from bot.middleware.base import BaseMiddleware, NextHandler

class MyMiddleware(BaseMiddleware):
    async def process(self, client, update, next):
        # Do something before
        await next(client, update)
        # Do something after
```

2. Register in `bot/core/bot.py`:

```python
from bot.middleware.mymiddleware import MyMiddleware
app.add_handler(MyMiddleware().create_handler(), group=1)
```

## 🧪 Testing

```bash
pytest
```

## 📝 License

MIT
