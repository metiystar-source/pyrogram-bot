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
    # Voice Chat
    # ========================================

    VC_JOINING = '🔄 در حال اتصال به voice chat... لطفاً کمی صبر کنید.'
    VC_JOINED = '✅ ربات با موفقیت به voice chat متصل شد!'
    VC_LEFT = '👋 ربات از voice chat خارج شد.'
    VC_ALREADY_CONNECTED = '⚠️ ربات از قبل در voice chat متصل است.'
    VC_NOT_CONNECTED = '❌ ربات در هیچ voice chat متصل نیست.'
    VC_NOT_FOUND = '❌ در این چت voice chat فعالی وجود ندارد. ابتدا یک voice chat را در گروه شروع کنید.'
    VC_JOIN_FAILED = '❌ ااتصال به voice chat ناموفق بود. لطفاً دوباره تلاش کنید.'
    VC_RECONNECTING = '🔁 اتصال قطع شد. در حال تلاش مجدد...'
    VC_RECONNECT_SUCCESS = '✅ اتصال مجدد با موفقیت انجام شد!'
    VC_RECONNECT_FAILED = '❌ اتصال مجدد پس از چندین تلاش ناموفق بود.'
    VC_NO_PERMISSION = '🚫 فقط ادمین‌ها می‌توانند از دستورات voice chat استفاده کنند.'
    VC_MONITOR_RUNNING = '✅ مانیتور voice chat فعال است.'
    VC_MONITOR_STOPPED = '⏸ مانیتور voice chat غیرفعال است.'
    VC_NOT_STARTED = '❌ سیستم voice chat راه‌اندازی نشده است.'
    VC_NOT_IN_GROUP = '❌ این دستور فقط در گروه‌ها قابل استفاده است.'

    @staticmethod
    def vc_status(status: dict) -> str:
        """Generate a voice chat status message."""
        if not status.get('connected'):
            return (
                '📊 **وضعیت Voice Chat**\n\n'
                f'• **چت:** `{status["chat_id"]}`\n'
                f'• **وضعیت:** {status.get("state_label", "نامشخص")}\n'
                f'• **متصل:** ❌ خیر'
            )

        return (
            '📊 **وضعیت Voice Chat**\n\n'
            f'• **چت:** `{status["chat_id"]}`\n'
            f'• **وضعیت:** {status.get("state_label", "نامشخص")}\n'
            f'• **متصل:** ✅ بله\n'
            f'• **تلاش‌های اتصال مجدد:** {status.get("reconnect_attempts", 0)}\n'
            f'• **کل اتصال‌های مجدد:** {status.get("total_reconnects", 0)}\n'
            + (f'• **آخرین خطا:** {status["last_error"]}\n' if status.get('last_error') else '')
            + (f'• **آخرین اتصال:** {status["last_joined_at"]}\n' if status.get('last_joined_at') else '')
        )

    @staticmethod
    def vc_all_status(all_status: dict) -> str:
        """Generate a status message for all voice chat connections."""
        if not all_status:
            return '📊 **وضعیت Voice Chat**\n\nربات در هیچ voice chat متصل نیست.'

        lines = ['📊 **وضعیت همه Voice Chatها**\n']
        for chat_id, status in all_status.items():
            connected = '✅' if status.get('connected') else '❌'
            state = status.get('state_label', 'نامشخص')
            lines.append(f'{connected} چت `{chat_id}` — {state}')

        lines.append(f'\n**کل اتصال‌های فعال:** {sum(1 for s in all_status.values() if s.get("connected"))}')
        return '\n'.join(lines)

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
    BTN_VC_JOIN = '🎤 اتصال به ویس'
    BTN_VC_LEAVE = '👋 قطع اتصال'
    BTN_VC_STATUS = '📊 وضعیت ویس'
    BTN_VC_RECONNECT = '🔁 اتصال مجدد'
