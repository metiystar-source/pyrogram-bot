# 🤖 Pyrogram Professional Bot

یک ربات تلگرام حرفه‌ای و Production-Ready با معماری تمیز (Clean Architecture)، ساخته‌شده با Pyrogram، Python 3.12+، PostgreSQL، Redis و FFmpeg.

[![Tests](https://img.shields.io/badge/tests-923-brightgreen)]()
[![Python](https://img.shields.io/badge/python-3.12+-blue)]()
[![Docker](https://img.shields.io/badge/docker-ready-blue)]()
[![License](https://img.shields.io/badge/license-MIT-green)]()

## ✨ ویژگی‌ها

- **معماری تمیز (Clean Architecture)** — ماژولار، قابل تست، قابل نگهداری
- **سیستم نقش و دسترسی (RBAC)** — ۶ نقش (Owner, Admin, Moderator, Premium, User, Banned) با ۳۰ دسترسی ریز
- **Voice Chat** — اتصال، قطع، اتصال مجدد خودکار، مانیتور سلامت
- **پخش رسانه** — FFmpeg برای transcoding با کیفیت قابل تنظیم
- **سیستم صف** — Play, Pause, Resume, Skip, Stop, Loop, Shuffle, Volume
- **سیستم Cache** — Redis با fallback خودکار به in-memory
- **مانیتورینگ عملکرد** — ردیابی RAM، CPU، GC
- **پاکسازی خودکار** — GC دوره‌ای، cache eviction، log cleanup
- **Health Check** — HTTP server با endpoints برای Docker/Railway
- **Auto Restart** — راه‌اندازی مجدد خودکار پس از crash
- **پشتیبانی از Docker** — Multi-stage build با FFmpeg و tini
- **Railway Ready** — پیکربندی آماده برای استقرار
- **۹۲۳ تست** — پوشش گسترده شامل سناریوهای شکست
- **رابط کاربری فارسی** — تمام پیام‌ها به زبان فارسی

---

## 📋 فهرست

1. [پیش‌نیازها](#-پیش‌نیازها)
2. [نصب](#-نصب)
3. [پیکربندی](#️-پیکربندی)
4. [اجرا](#-اجرا)
5. [ساختار پروژه](#-ساختار-پروژه)
6. [دستورات](#-دستورات)
7. [سیستم‌ها](#-سیستم‌ها)
8. [تست](#-تست)
9. [استقرار](#-استقرار)
10. [عیب‌یابی](#-عیب‌یابی)

---

## 🔧 پیش‌نیازها

### الزامی

| نیازمندی | نسخه | توضیح |
|----------|------|-------|
| Python | 3.12+ | زبان برنامه‌نویسی |
| PostgreSQL | 14+ | پایگاه داده |
| pip | 23+ | مدیریت پکیج‌ها |

### اختیاری (برای قابلیت‌های کامل)

| نیازمندی | نسخه | توضیح |
|----------|------|-------|
| Redis | 7+ | کش و rate limiting |
| FFmpeg | 6+ | پردازش رسانه |
| Docker | 24+ | containerization |

### دریافت اطلاعات تلگرام

1. **Bot Token**: با [@BotFather](https://t.me/BotFather) صحبت کنید → `/newbot`
2. **API ID و API Hash**: به [my.telegram.org](https://my.telegram.org) بروید → API Development Tools
3. **Owner ID**: خودتان به [@userinfobot](https://t.me/userinfobot) پیام دهید

---

## 📦 نصب

### روش ۱: نصب محلی (توسعه)

```bash
# 1. کلون کردن پروژه
git clone <repository-url>
cd pyrogram-bot

# 2. ایجاد محیط مجازی
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# یا: venv\Scripts\activate  # Windows

# 3. نصب وابستگی‌ها
pip install -r requirements.txt

# 4. کپی فایل environment
cp .env.example .env

# 5. ویرایش .env با مقادیر خودتان
nano .env
```

### روش ۲: Docker Compose (توصیه‌شده)

```bash
# 1. کلون کردن
git clone <repository-url>
cd pyrogram-bot

# 2. کپی و ویرایش environment
cp .env.example .env
nano .env

# 3. اجرا با Docker Compose
docker-compose up -d
```

این روش شامل PostgreSQL، Redis و ربات است — همه با یک دستور.

### روش ۳: نصب دستی FFmpeg (برای پخش رسانه)

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# CentOS/RHEL
sudo yum install ffmpeg
```

---

## ⚙️ پیکربندی

فایل `.env` را با مقادیر زیر پر کنید:

### تنظیمات الزامی

```bash
# اطلاعات ربات (از BotFather)
BOT_TOKEN=123456789:AAExampleBotToken
API_ID=1234567
API_HASH=abcdef1234567890abcdef1234567890

# مالک ربات (Telegram User ID)
BOT_OWNER_ID=123456789

# دیتابیس
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/pyrogram_bot
```

### تنظیمات اختیاری

```bash
# محیط
ENVIRONMENT=development  # development | production

# لاگ
LOG_LEVEL=DEBUG  # DEBUG | INFO | WARNING | ERROR | CRITICAL

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_WINDOW=60      # ثانیه
RATE_LIMIT_MAX=20         # حداکثر درخواست

# Redis (اختیاری - برای عملکرد بهتر)
REDIS_ENABLED=false
REDIS_URL=redis://localhost:6379/0

# Cache TTL (ثانیه)
CACHE_TTL_SETTINGS=300     # 5 دقیقه
CACHE_TTL_PERMISSIONS=60  # 1 دقیقه
CACHE_TTL_USER=120        # 2 دقیقه

# Database Pool
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_STATEMENT_TIMEOUT=10000  # میلی‌ثانیه

# Performance
GC_INTERVAL_SECONDS=300          # GC هر 5 دقیقه
CACHE_CLEANUP_INTERVAL=600       # Cache cleanup هر 10 دقیقه
PERFORMANCE_MONITOR_INTERVAL=60  # مانیتور هر 1 دقیقه

# Health Check
HEALTH_CHECK_PORT=8080

# Auto Restart
AUTO_RESTART=true
MAX_RESTART_ATTEMPTS=5
RESTART_DELAY_SECONDS=10

# Voice Chat (اختیاری)
USE_MOCK_VC=false                # true برای توسعه بدون PyTgCalls
VC_MONITOR_INTERVAL=30
VC_RECONNECT_MAX_ATTEMPTS=5
VC_RECONNECT_INITIAL_DELAY=1.0
VC_RECONNECT_MAX_DELAY=60.0
```

### چک‌لیست Production

قبل از استقرار در production، موارد زیر را بررسی کنید:

- [ ] `ENVIRONMENT=production` تنظیم شده
- [ ] `BOT_TOKEN` معتبر است
- [ ] `DATABASE_URL` به دیتابیس production اشاره می‌کند
- [ ] `JWT_ACCESS_SECRET` و `JWT_REFRESH_SECRET` یکتا و حداقل ۳۲ کاراکتر
- [ ] `REDIS_ENABLED=true` و `REDIS_URL` تنظیم شده
- [ ] `LOG_LEVEL=INFO` یا `WARNING` (نه `DEBUG`)
- [ ] `RATE_LIMIT_ENABLED=true`
- [ ] FFmpeg روی سرور نصب است
- [ ] پورت `8080` برای Health Check باز است

---

## 🚀 اجرا

### اجرای محلی

```bash
# فعال‌سازی محیط مجازی
source venv/bin/activate

# اجرای ربات
python -m bot.main
```

### اجرا با Docker

```bash
# Build و اجرا
docker-compose up -d

# مشاهده لاگ‌ها
docker-compose logs -f bot

# توقف
docker-compose down

# بازسازی پس از تغییر کد
docker-compose up -d --build
```

### اجرا در حالت توسعه (Hot Reload)

```bash
# با docker-compose.override.yml (خودکار بارگذاری می‌شود)
docker-compose up -d
```

### بررسی سلامت

پس از اجرا، Health Check را تست کنید:

```bash
# Shallow check (process alive)
curl http://localhost:8080/health

# Deep check (DB + Redis + bot ready)
curl http://localhost:8080/health/ready

# آمار عملکرد
curl http://localhost:8080/health/stats
```

---

## 📁 ساختار پروژه

```
pyrogram-bot/
├── bot/                          # کد اصلی ربات
│   ├── core/                     # هسته برنامه
│   │   ├── bot.py                # ایجاد و مدیریت Pyrogram Client
│   │   ├── config.py             # پیکربندی (Pydantic Settings)
│   │   ├── database.py           # اتصال PostgreSQL (SQLAlchemy async)
│   │   ├── logger.py             # سیستم لاگ (structlog + rich)
│   │   └── redis_client.py       # Redis client با fallback
│   │
│   ├── models/                   # مدل‌های دیتابیس
│   │   ├── base.py               # BaseModel (UUID, timestamps)
│   │   ├── user.py               # مدل کاربر با نقش‌ها
│   │   ├── setting.py            # تنظیمات key-value
│   │   ├── queue_track.py        # آهنگ‌های صف
│   │   ├── audit_log.py          # لاگ امنیتی
│   │   └── event_log.py          # لاگ رویدادها
│   │
│   ├── repositories/             # لایه دسترسی داده (Repository Pattern)
│   │   ├── base.py               # BaseRepository (CRUD)
│   │   ├── user_repository.py
│   │   ├── setting_repository.py
│   │   ├── queue_track_repository.py
│   │   ├── audit_log_repository.py
│   │   └── event_log_repository.py
│   │
│   ├── services/                 # لایه منطق کسب‌وکار
│   │   ├── user_service.py       # مدیریت کاربران
│   │   ├── auth_service.py       # احراز هویت
│   │   ├── setting_service.py    # تنظیمات با defaults
│   │   ├── log_services.py       # AuditLog + EventLog services
│   │   ├── cache/                # سیستم Cache
│   │   │   ├── cache_service.py          # Cache abstraction
│   │   │   ├── cached_setting_service.py # Redis-first settings
│   │   │   ├── cached_permission_checker.py
│   │   │   ├── performance_monitor.py    # RAM/CPU monitoring
│   │   │   └── cleanup_service.py        # Periodic cleanup
│   │   ├── media/                # سیستم پخش رسانه
│   │   │   ├── media_types.py    # فرمت‌ها، کیفیت‌ها
│   │   │   ├── media_source.py   # MediaSource + MediaInfo
│   │   │   ├── media_validator.py # ffprobe validation
│   │   │   ├── manager.py        # MediaPlayerManager
│   │   │   ├── resource_manager.py # Memory leak prevention
│   │   │   └── player/           # Player implementations
│   │   │       ├── player_interface.py   # IMediaPlayer ABC
│   │   │       ├── ffmpeg_player.py     # FFmpeg player
│   │   │       ├── ffmpeg_process.py    # Process wrapper
│   │   │       ├── mock_player.py       # Mock for testing
│   │   │       └── factory.py           # Player factory
│   │   ├── queue/                # سیستم صف
│   │   │   ├── types.py          # LoopMode, QueueState, ShuffleMode
│   │   │   ├── queue_entry.py    # Queue item
│   │   │   ├── media_queue.py    # Per-chat queue
│   │   │   ├── queue_manager.py  # Queue orchestrator
│   │   │   ├── shuffle_engine.py # Fisher-Yates shuffle
│   │   │   └── volume_control.py # Volume (0-200%)
│   │   ├── security/             # سیستم امنیت
│   │   │   ├── permissions.py    # 30 granular permissions
│   │   │   ├── roles.py          # 6 role definitions
│   │   │   ├── permission_checker.py
│   │   │   ├── security_manager.py # Security orchestrator
│   │   │   └── permission_filters.py # Pyrogram filters
│   │   └── voice/                # سیستم Voice Chat
│   │       ├── states.py         # State machine
│   │       ├── events.py         # Event system
│   │       ├── reconnection.py   # Exponential backoff
│   │       ├── monitor.py        # Health monitor
│   │       ├── manager.py        # VoiceChatManager
│   │       └── client/           # Voice chat clients
│   │           ├── client_interface.py  # IVoiceChatClient ABC
│   │           ├── mock_client.py       # Mock client
│   │           ├── pytgcalls_client.py  # Real PyTgCalls
│   │           └── factory.py           # Client factory
│   │
│   ├── handlers/                 # Pyrogram handlers
│   │   ├── command/              # Command handlers
│   │   │   ├── base.py           # BaseCommandHandler
│   │   │   ├── start.py          # /start
│   │   │   ├── help.py           # /help
│   │   │   ├── ping.py           # /ping
│   │   │   ├── admin.py          # /admin, /stats, /promote, /ban
│   │   │   ├── voice_chat.py     # /vc_join, /vc_leave, /vc_status
│   │   │   ├── media_player.py   # /play, /stop, /pause, /resume
│   │   │   ├── queue.py          # /qadd, /qplay, /qskip, /qloop
│   │   │   └── performance.py    # /perf, /cache, /cleanup, /gc
│   │   ├── callback/             # Callback query handlers
│   │   │   ├── base.py
│   │   │   ├── main_menu.py
│   │   │   └── profile.py
│   │   └── message/              # Message handlers
│   │       ├── base.py
│   │       ├── echo.py
│   │       └── welcome.py
│   │
│   ├── middleware/               # Pyrogram middleware
│   │   ├── base.py               # BaseMiddleware
│   │   ├── logging.py            # لاگ همه درخواست‌ها
│   │   ├── auth.py               # احراز هویت کاربر
│   │   ├── permission.py         # بررسی دسترسی
│   │   └── rate_limit.py         # محدودیت نرخ
│   │
│   ├── filters/                  # Pyrogram filters
│   │   └── custom.py             # admin, owner, role filters
│   │
│   ├── keyboards/                # Keyboards
│   │   ├── inline.py             # Inline keyboards
│   │   └── reply.py              # Reply keyboards
│   │
│   ├── i18n/                     # Internationalization
│   │   └── messages.py           # پیام‌های فارسی
│   │
│   ├── health/                   # Health Check
│   │   └── health_server.py      # HTTP server
│   │
│   ├── utils/                    # ابزارهای کمکی
│   │   └── helpers.py
│   │
│   ├── container/                # Dependency Injection
│   │   └── dependency_container.py
│   │
│   └── main.py                   # نقطه ورود + auto-restart
│
├── tests/                        # تست‌ها (923 تست)
│   ├── core/                     # تست config و edge cases
│   ├── docker/                   # تست Docker و Health Check
│   ├── failures/                 # سناریوهای شکست
│   ├── fixtures/                 # فایل‌های تست (MP3, WAV)
│   ├── i18n/                     # تست پیام‌ها
│   ├── media/                    # تست پخش رسانه
│   ├── middleware/               # تست middleware
│   ├── optimization/             # تست cache و performance
│   ├── persistence/              # تست دیتابیس
│   ├── queue/                    # تست صف
│   ├── security/                 # تست امنیت
│   ├── services/                 # تست services
│   └── voice/                    # تست voice chat
│
├── docker/                       # Docker files
│   ├── entrypoint.sh             # انتظار برای DB/Redis + start
│   └── healthcheck.sh            # Health check script
│
├── Dockerfile                    # Multi-stage build
├── docker-compose.yml            # PostgreSQL + Redis + Bot
├── docker-compose.override.yml   # تنظیمات توسعه
├── railway.json                  # Railway config
├── railway.toml                  # Railway config alt
├── Procfile                      # Heroku/Procfile
├── requirements.txt              # Python dependencies
├── .env.example                  # نمونه environment
├── .dockerignore                 # Docker ignore
├── .gitignore                    # Git ignore
├── pytest.ini                    # pytest config
└── README.md                     # این فایل
```

---

## 📜 دستورات

### دستورات عمومی

| دستور | توضیح | دسترسی |
|-------|-------|--------|
| `/start` | شروع کار با ربات | همه |
| `/help` | نمایش راهنما | همه |
| `/ping` | تست سرعت پاسخ | همه |

### دستورات ادمین

| دستور | توضیح |
|-------|-------|
| `/admin` | پنل مدیریت |
| `/stats` | آمار ربات |
| `/promote @username` | ارتقا به ادمین |
| `/demote @username` | تنزل به کاربر |
| `/ban @username` | مسدود کردن کاربر |
| `/unban @username` | رفع مسدودیت |

### دستورات Voice Chat

| دستور | توضیح |
|-------|-------|
| `/vc_join` | اتصال به voice chat |
| `/vc_leave` | خروج از voice chat |
| `/vc_status` | وضعیت اتصال |
| `/vc_reconnect` | اتصال مجدد |

### دستورات پخش رسانه

| دستور | توضیح |
|-------|-------|
| `/play <path_or_url> [quality]` | شروع پخش |
| `/pause` | توقف موقت |
| `/resume` | ادامه پخش |
| `/stop` | توقف کامل |
| `/mp_status` | وضعیت پخش |

### دستورات صف

| دستور | توضیح |
|-------|-------|
| `/qadd <path>` | افزودن آهنگ به صف |
| `/qplay` | شروع پخش صف |
| `/qpause` | توقف موقت |
| `/qresume` | ادامه پخش |
| `/qskip` | آهنگ بعدی |
| `/qprev` | آهنگ قبلی |
| `/qstop` | توقف و ریست |
| `/qqueue` | نمایش لیست صف |
| `/qstatus` | وضعیت صف |
| `/qloop` | تغییر حالت تکرار (NONE→ALL→SINGLE) |
| `/qshuffle` | روشن/خاموش شافل |
| `/qvolume <0-200>` | تنظیم صدا |
| `/qmute` | قطع/وصل صدا |
| `/qremove <pos>` | حذف آهنگ |
| `/qclear` | پاک کردن صف |
| `/qjump <pos>` | پرش به آهنگ |

### دستورات عملکرد

| دستور | توضیح |
|-------|-------|
| `/perf` | آمار RAM/CPU/Cache |
| `/cache` | مدیریت کش |
| `/cleanup` | پاکسازی اجباری |
| `/gc` | اجبار garbage collection |

---

## 🏗️ سیستم‌ها

### ۱. سیستم نقش و دسترسی (RBAC)

```
نقش‌ها (۶ نقش با سلسله مراتب):
├── 👑 Owner (level 100) — همه دسترسی‌ها
├── 🔧 Admin (level 80) — مدیریت کامل
├── 🛡️ Moderator (level 50) — مدیریت صف و ویس
├── ⭐ Premium (level 20) — کنترل رسانه
├── 👤 User (level 10) — استفاده پایه
└── 🚫 Banned (level 0) — بدون دسترسی

دسترسی‌ها (۳۰ دسترسی در ۶ دسته):
├── General (USE_BOT, VIEW_STATUS)
├── Media (PLAY, PAUSE, RESUME, STOP, SEEK)
├── Queue (ADD, REMOVE, CLEAR, SKIP, LOOP, SHUFFLE, VOLUME, MUTE)
├── Voice Chat (JOIN, LEAVE, RECONNECT, STATUS)
├── User Management (VIEW, PROMOTE, DEMOTE, BAN, UNBAN)
└── Bot Management (STATS, BROADCAST, MANAGE_PERMS, SHUTDOWN)
```

### ۲. سیستم Voice Chat

- **اتصال خودکار**: join با تشخیص خودکار voice chat فعال
- **اتصال مجدد خودکار**: با exponential backoff (1s → 2s → 4s → ... → 60s)
- **مانیتور سلامت**: بررسی هر ۳۰ ثانیه، اتصال مجدد در صورت قطع
- **State Machine**: IDLE → CONNECTING → CONNECTED → DISCONNECTING
- **Event System**: pub/sub برای JOINED, LEFT, RECONNECT_*

### ۳. سیستم پخش رسانه

- **FFmpeg**: transcoding به raw PCM 48kHz stereo
- **کیفیت قابل تنظیم**: LOW, MEDIUM, HIGH, ORIGINAL
- **اعتبارسنجی**: بررسی فرمت، حجم (max 100MB)، مدت (max 60min)
- **مدیریت منابع**: محدودیت ۵ استریم همزمان، cleanup خودکار
- **جلوگیری از memory leak**: stderr buffer cap، stdout streaming، process termination

### ۴. سیستم صف

- **عملیات کامل**: Play, Pause, Resume, Skip, Stop
- **حلقه**: NONE, ALL, SINGLE
- **شافل**: Fisher-Yates با seed قابل تنظیم
- **صددا**: ۰ تا ۲۰۰٪ با mute/unmute
- **Persistence**: ذخیره در دیتابیس برای بازیابی پس از restart

### ۵. سیستم Cache

- **Redis**: کش تنظیمات، دسترسی‌ها، کاربران
- **Fallback خودکار**: اگر Redis نباشد، in-memory cache استفاده می‌شود
- **TTL قابل تنظیم**: Settings (5min), Permissions (1min), Users (2min)
- **Rate Limiting**: Redis-based برای multi-process

### ۶. سیستم مانیتورینگ

- **Performance Monitor**: ردیابی RAM (RSS/VMS)، CPU، GC
- **آستانه‌های هشدار**: RAM 256MB/512MB، CPU 80%/95%
- **Cleanup خودکار**: GC هر ۵ دقیقه، cache eviction هر ۱۰ دقیقه
- **Log Cleanup**: audit logs >90 روز، event logs >30 روز

---

## 🧪 تست

### اجرای همه تست‌ها

```bash
# همه تست‌ها
python -m pytest tests/

# با خروجی verbose
python -m pytest tests/ -v

# فقط یک دسته
python -m pytest tests/security/
python -m pytest tests/queue/
python -m pytest tests/media/

# با coverage
python -m pytest tests/ --cov=bot --cov-report=html
```

### آمار تست‌ها

| دسته | تعداد تست | توضیح |
|------|----------|-------|
| failures | 206 | سناریوهای شکست |
| queue | 130 | صف پخش |
| media | 117 | پخش رسانه |
| voice | 82 | Voice Chat |
| security | 67 | امنیت |
| optimization | 64 | Cache و performance |
| docker | 56 | Docker و Health Check |
| persistence | 50 | دیتابیس |
| i18n | 34 | پیام‌ها |
| core | 22 | Config |
| services | 23 | Services |
| middleware | 16 | Middleware |
| **مجموع** | **923** | |

### تست‌های خاص

```bash
# فقط سناریوهای شکست
python -m pytest tests/failures/

# تست integration با FFmpeg واقعی
python -m pytest tests/media/test_ffmpeg_integration.py

# تست Health Check server
python -m pytest tests/docker/test_health_server.py
```

---

## 🚢 استقرار

### Railway

1. Repo را به [Railway](https://railway.app) متصل کنید
2. PostgreSQL addon اضافه کنید
3. Redis addon اضافه کنید (اختیاری)
4. Environment variables را تنظیم کنید (از `.env.example`)
5. Deploy — Railway خودش `railway.json` را می‌خواند

```bash
# نصب Railway CLI
npm install -g @railway/cli

# Login
railway login

# Deploy
railway up
```

### Docker (VPS)

```bash
# Build image
docker build -t pyrogram-bot .

# Run with external DB
docker run -d \
  --name bot \
  --env-file .env \
  -p 8080:8080 \
  --restart unless-stopped \
  pyrogram-bot
```

### Docker Compose (کامل)

```bash
# شامل PostgreSQL + Redis + Bot
docker-compose up -d

# مشاهده لاگ‌ها
docker-compose logs -f bot

# توقف
docker-compose down

# پاکسازی کامل (شامل volumes)
docker-compose down -v
```

---

## 🔍 عیب‌یابی

### ربات روشن نمی‌شود

```bash
# بررسی لاگ‌ها
docker-compose logs bot

# بررسی Health Check
curl http://localhost:8080/health/ready

# بررسی دیتابیس
docker-compose exec postgres pg_isready -U postgres

# بررسی Redis
docker-compose exec redis redis-cli ping
```

### خطای "FFmpeg not found"

```bash
# بررسی نصب بودن FFmpeg
docker-compose exec bot which ffmpeg

# نصب در container
docker-compose exec bot apt-get install -y ffmpeg
```

### خطای "Database connection failed"

```bash
# بررسی اتصال دیتابیس
docker-compose exec postgres psql -U postgres -d pyrogram_bot -c "SELECT 1;"

# بررسی DATABASE_URL
docker-compose exec bot env | grep DATABASE_URL

# بررسی log دیتابیس
docker-compose logs postgres
```

### خطای "Redis connection failed"

```bash
# بررسی اتصال Redis
docker-compose exec redis redis-cli ping

# بررسی REDIS_URL
docker-compose exec bot env | grep REDIS

# اگر Redis ندارید، REDIS_ENABLED=false تنظیم کنید
```

### مصرف بالای RAM

```bash
# بررسی عملکرد
docker-compose exec bot curl http://localhost:8080/health/stats

# یا در تلگرام:
/perf

# پاکسازی اجباری
/cleanup

# فقط GC
/gc
```

### Voice Chat کار نمی‌کند

```bash
# بررسی وضعیت
/vc_status

# اتصال مجدد
/vc_reconnect

# اگر pytgcalls نصب نیست:
pip install pytgcalls tgcalls

# یا در توسعه، از mock استفاده کنید:
# .env: USE_MOCK_VC=true
```

### پاکسازی cache

```bash
# در تلگرام:
/cache clear

# یا دستی:
docker-compose exec bot curl -X DELETE http://localhost:8080/cache
```

---

## 📊 آمار پروژه

| مورد | تعداد |
|------|-------|
| فایل‌های Python سورس | 118 |
| فایل‌های تست | 55 |
| تعداد تست‌ها | 923 |
| خطوط کد تست | ~9,000 |
| دستورات ربات | 40+ |
| مدل‌های دیتابیس | 6 |
| نقش‌ها | 6 |
| دسترسی‌ها | 30 |
| سرویس‌ها | 15+ |

---

## 📝 لایسنس

MIT License — آزاد برای استفاده شخصی و تجاری.

---

## 🤝 مشارکت

1. Fork کنید
2. Branch بسازید (`git checkout -b feature/amazing`)
3. Commit کنید (`git commit -m 'Add amazing feature'`)
4. Push کنید (`git push origin feature/amazing`)
5. Pull Request بسازید

---

## 📞 پشتیبانی

- **Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Telegram**: [@YourSupportBot](https://t.me/YourSupportBot)

---

<div align="center">

**ساخته‌شده با ❤️ برای جامعه فارسی‌زبان تلگرام**

</div>
