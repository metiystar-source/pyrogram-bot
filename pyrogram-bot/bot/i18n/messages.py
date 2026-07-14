"""
messages.py

All user-facing messages in Persian (Farsi).

Centralizing messages here makes it easy to:
- Translate to other languages later
- Maintain consistent tone and wording
- Update messages without touching handler code

SOLID:
- Single Responsibility: only holds message strings
"""

from bot.models.user import User, UserRole


class Messages:
    """All Persian messages used by the bot."""

    # ========================================
    # Welcome / Start
    # ========================================

    WELCOME = (
        '👋 سلام {name}!\n\n'
        'به {bot_name} خوش آمدید.\n'
        'برای شروع، روی دکمه‌های منو زیر کلیک کنید.'
    )

    WELCOME_BACK = (
        '👋 سلام دوباره {name}!\n'
        'خوشحالم که برگشتید. چطور می‌تونم کمکتون کنم؟'
    )

    # ========================================
    # Help
    # ========================================

    HELP_USER = (
        '📖 **راهنمای ربات**\n\n'
        '**دستورات موجود:**\n'
        '• `/start` - شروع کار با ربات\n'
        '• `/help` - نمایش این راهنما\n'
        '• `/menu` - نمایش منوی اصلی\n'
        '• `/profile` - مشاهده پروفایل شما\n'
        '• `/ping` - تست سرعت پاسخ\n\n'
        'برای پشتیبانی با ادمین در ارتباط باشید.'
    )

    HELP_ADMIN = (
        '📖 **راهنمای ادمین**\n\n'
        '**دستورات کاربر:**\n'
        '• `/start` - شروع\n'
        '• `/help` - راهنما\n'
        '• `/menu` - منو\n'
        '• `/profile` - پروفایل\n'
        '• `/ping` - تست\n\n'
        '**دستورات ادمین:**\n'
        '• `/admin` - پنل ادمین\n'
        '• `/stats` - آمار ربات\n'
        '• `/promote @username` - ارتقای کاربر به ادمین\n'
        '• `/demote @username` - تنزل ادمین به کاربر\n'
        '• `/ban @username` - مسدود کردن کاربر\n'
        '• `/unban @username` - رفع مسدودیت\n'
    )

    # ========================================
    # Menu
    # ========================================

    MENU_TITLE = '🏠 **منوی اصلی**\n\nلطفاً یک گزینه را انتخاب کنید:'

    # ========================================
    # Profile
    # ========================================

    @staticmethod
    def profile(user: User) -> str:
        """Generate a profile message for a user."""
        return (
            '👤 **پروفایل شما**\n\n'
            f'• **نام:** {user.full_name}\n'
            f'• **شناسه تلگرام:** `{user.telegram_id}`\n'
            f'• **یوزرنیم:** @{user.username}' if user.username else '• **یوزرنیم:** ندارد' + '\n'
            f'• **نقش:** {user.display_role}\n'
            f'• **وضعیت:** {"فعال ✅" if user.is_active else "غیرفعال ❌"}\n'
            f'• **تعداد دستورات:** {user.total_commands}\n'
            f'• **تاریخ عضویت:** {user.created_at.strftime("%Y-%m-%d")}\n'
            f'• **آخرین فعالیت:** {user.last_activity.strftime("%Y-%m-%d %H:%M")}'
        )

    # ========================================
    # Admin
    # ========================================

    ADMIN_PANEL = (
        '🔧 **پنل مدیریت**\n\n'
        'یک گزینه را انتخاب کنید:'
    )

    @staticmethod
    def stats(stats: dict) -> str:
        """Generate a stats message."""
        return (
            '📊 **آمار ربات**\n\n'
            f'• **کل کاربران:** {stats["total"]}\n'
            f'• **کاربران فعال:** {stats["active"]}\n'
            f'• **ادمین‌ها:** {stats["admins"]}\n'
            f'• **مسدود شده‌ها:** {stats["banned"]}\n'
        )

    USER_PROMOTED = '✅ کاربر با موفقیت به ادمین ارتقا یافت.'
    USER_DEMOTED = '✅ ادمین با موفقیت به کاربر عادی تبدیل شد.'
    USER_BANNED = '✅ کاربر با موفقیت مسدود شد.'
    USER_UNBANNED = '✅ مسدودیت کاربر با موفقیت برداشته شد.'
    USER_NOT_FOUND = '❌ کاربر یافت نشد.'
    USER_ALREADY_ADMIN = '⚠️ این کاربر از قبل ادمین است.'
    USER_NOT_ADMIN = '⚠️ این کاربر ادمین نیست.'

    # ========================================
    # Errors
    # ========================================

    ERROR_OCCURRED = (
        '❌ متاسفانه خطایی رخ داد.\n'
        'لطفاً دوباره تلاش کنید یا با ادمین تماس بگیرید.'
    )

    PERMISSION_DENIED = '🚫 شما دسترسی لازم برای این عملیات را ندارید.'
    BANNED_USER_ACTION = '🚫 شما مسدود شده‌اید و نمی‌توانید از ربات استفاده کنید.'

    # ========================================
    # Rate Limiting
    # ========================================

    RATE_LIMITED = (
        '⏳ درخواست‌های زیادی ارسال کردید.\n'
        'لطفاً چند ثانیه دیگر تلاش کنید.'
    )

    # ========================================
    # Misc
    # ========================================

    USER_BANNED = '🚫 شما مسدود شده‌اید و نمی‌توانید از این ربات استفاده کنید.'

    UNKNOWN_CALLBACK = '⚠️ این دکمه دیگر فعال نیست.'

    PONG = '🏓 پونگ! ربات فعال است.'

    CANCELLED = '❌ عملیات لغو شد.'

    NOT_IMPLEMENTED = '🔧 این بخش به‌زودی پیاده‌سازی می‌شود.'

    INVALID_COMMAND = '❌ دستور نامعتبر. برای راهنما `/help` را بفرستید.'

    # ========================================
    # Inline buttons
    # ========================================

    BTN_PROFILE = '👤 پروفایل من'
    BTN_HELP = '📖 راهنما'
    BTN_SETTINGS = '⚙️ تنظیمات'
    BTN_BACK = '🔙 بازگشت'
    BTN_CLOSE = '❌ بستن'
    BTN_STATS = '📊 آمار'
    BTN_USERS = '👥 کاربران'
    BTN_BROADCAST = '📢 پیام همگانی'
