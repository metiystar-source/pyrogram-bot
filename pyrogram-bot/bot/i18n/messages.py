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
        username_line = f'• **یوزرنیم:** @{user.username}\n' if user.username else '• **یوزرنیم:** ندارد\n'
        return (
            '👤 **پروفایل شما**\n\n'
            f'• **نام:** {user.full_name}\n'
            f'• **شناسه تلگرام:** `{user.telegram_id}`\n'
            f'{username_line}'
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
    BTN_PLAY = '▶️ پخش'
    BTN_PAUSE = '⏸️ توقف موقت'
    BTN_RESUME = '▶️ ادامه'
    BTN_STOP = '⏹️ توقف'
    BTN_SKIP = '⏭️ بعدی'

    # ========================================
    # Media Player
    # ========================================

    MP_NOT_STARTED = '❌ سیستم پخش رسانه راه‌اندازی نشده است.'
    MP_NOT_PLAYING = '❌ هیچ رسانه‌ای در حال پخش نیست.'
    MP_ALREADY_PLAYING = '⚠️ در حال حاضر رسانه‌ای در حال پخش است. ابتدا `/stop` را بفرستید.'
    MP_PLAYING = '▶️ در حال پخش...'
    MP_PAUSED = '⏸️ پخش متوقف شد. برای ادامه `/resume` را بفرستید.'
    MP_RESUMED = '▶️ پخش ادامه یافت.'
    MP_STOPPED = '⏹️ پخش متوقف شد.'
    MP_FINISHED = '✅ پخش رسانه به پایان رسید.'
    MP_LOADING = '🔄 در حال بارگذاری رسانه...'
    MP_FILE_NOT_FOUND = '❌ فایل یافت نشد.'
    MP_FORMAT_NOT_SUPPORTED = '❌ این فرمت پشتیبانی نمی‌شود. فرمت‌های مجاز: mp3, wav, ogg, m4a, mp4, mkv, webm'
    MP_FILE_TOO_LARGE = '❌ حجم فایل بیش از حد مجاز است.'
    MP_FILE_TOO_LONG = '❌ مدت فایل بیش از حد مجاز است.'
    MP_FFMPEG_ERROR = '❌ خطای پردازش رسانه. لطفاً فایل دیگری امتحان کنید.'
    MP_FFMPEG_NOT_FOUND = '❌ FFmpeg روی سرور نصب نیست.'
    MP_RESOURCE_LIMIT = '❌ تعداد پخش همزمان به حداکثر رسیده است.'
    MP_NO_FILE = '❌ لطفاً یک فایل یا لینک رسانه ارسال کنید. مثال: `/play /path/to/song.mp3`'

    @staticmethod
    def mp_now_playing(info: dict) -> str:
        """Generate a 'now playing' message from media info."""
        media = info.get('media', {})
        title = media.get('title', 'نامشخص')
        duration = media.get('duration_formatted', '??:??')
        quality = info.get('quality', 'medium')
        media_type = media.get('media_type', 'audio')
        type_icon = '🎵' if media_type == 'audio' else '🎬'

        return (
            f'{type_icon} **در حال پخش**\n\n'
            f'• **عنوان:** {title}\n'
            f'• **مدت:** {duration}\n'
            f'• **کیفیت:** {quality}\n\n'
            f'دستورات: `/pause` `/resume` `/stop`'
        )

    @staticmethod
    def mp_status(status: dict) -> str:
        """Generate a media player status message."""
        if not status.get('playing'):
            state_label = status.get('state_label', 'غیرفعال')
            return (
                '📊 **وضعیت پخش**\n\n'
                f'• **وضعیت:** {state_label}'
            )

        media = status.get('media', {})
        title = media.get('title', 'نامشخص')
        duration = media.get('duration_formatted', '??:??')
        position = status.get('position_formatted', '??:??')
        quality = status.get('quality', 'medium')
        state_label = status.get('state_label', 'در حال پخش')

        return (
            '📊 **وضعیت پخش**\n\n'
            f'• **عنوان:** {title}\n'
            f'• **وضعیت:** {state_label}\n'
            f'• **موقعیت:** {position} / {duration}\n'
            f'• **کیفیت:** {quality}'
        )

    # ========================================
    # Queue System
    # ========================================

    QUEUE_EMPTY = '📋 صف خالی است. با `/qadd <لینک_یا_مسیر>` آهنگ اضافه کنید.'
    QUEUE_NOT_STARTED = '❌ سیستم صف راه‌اندازی نشده است.'
    QUEUE_NOT_PLAYING = '❌ هیچ آهنگی در حال پخش نیست.'
    QUEUE_ADDED = '✅ آهنگ به صف اضافه شد (موقعیت: {position})'
    QUEUE_ADDED_NEXT = '✅ آهنگ بعد از آهنگ فعلی اضافه شد (موقعیت: {position})'
    QUEUE_REMOVED = '✅ آهنگ حذف شد: {title}'
    QUEUE_CLEARED = '✅ صف پاک شد ({count} آهنگ حذف شد)'
    QUEUE_FULL = '❌ صف پر است (حداکثر {max} آهنگ)'
    QUEUE_SKIPPED = '⏭️ رفت به آهنگ بعدی: {title}'
    QUEUE_SKIPPED_END = '✅ صف به پایان رسید.'
    QUEUE_PREVIOUS = '⏮️ رفت به آهنگ قبلی: {title}'
    QUEUE_STOPPED = '⏹️ پخش متوقف شد و صف ریست شد.'
    QUEUE_JUMPED = '⏯️ پرش به آهنگ {position}: {title}'
    QUEUE_INVALID_POSITION = '❌ موقعیت نامعتبر. بازه مجاز: 1 تا {max}'
    QUEUE_VOLUME_SET = '🔊 صدا روی {volume}% تنظیم شد'
    QUEUE_VOLUME_MUTED = '🔇 صدا قطع شد'
    QUEUE_VOLUME_UNMUTED = '🔊 صدا وصل شد ({volume}%)'
    QUEUE_LOOP_CHANGED = '{label}'
    QUEUE_SHUFFLE_CHANGED = '{label}'
    QUEUE_NO_SOURCE = '❌ لطفاً مسیر یا لینک آهنگ را ارسال کنید.\nمثال: `/qadd /path/to/song.mp3`'

    @staticmethod
    def queue_status(status: dict) -> str:
        """Generate a queue status message."""
        state_label = status.get('state_label', 'متوقف')
        size = status.get('size', 0)
        loop_label = status.get('loop_label', '🔁 خاموش')
        shuffle_label = status.get('shuffle_label', '🔀 خاموش')
        volume = status.get('volume', {}).get('volume', 100) if isinstance(status.get('volume'), dict) else 100
        is_muted = status.get('volume', {}).get('is_muted', False) if isinstance(status.get('volume'), dict) else False

        lines = [
            '📋 **وضعیت صف**\n',
            f'• **وضعیت:** {state_label}',
            f'• **تعداد آهنگ‌ها:** {size}',
            f'• **تکرار:** {loop_label}',
            f'• **شافل:** {shuffle_label}',
        ]

        if is_muted:
            lines.append('• **صدا:** 🔇 بی‌صدا')
        else:
            lines.append(f'• **صدا:** 🔊 {volume}%')

        current = status.get('current_track')
        if current:
            lines.append(f'\n🎵 **در حال پخش:** {current.get("title", "نامشخص")}')

        upcoming = status.get('upcoming', [])
        if upcoming:
            lines.append('\n📋 **آهنگ‌های بعدی:**')
            for i, track in enumerate(upcoming[:5], 1):
                title = track.get('title', 'نامشخص')
                duration = track.get('duration', '??:??')
                lines.append(f'  {i}. {title} ({duration})')

        if not current and not upcoming and size == 0:
            lines.append('\n💡 با `/qadd <مسیر>` آهنگ اضافه کنید')

        return '\n'.join(lines)

    @staticmethod
    def queue_list(tracks: list, current_position: int = -1) -> str:
        """Generate a queue list message."""
        if not tracks:
            return '📋 **صف پخش**\n\nصف خالی است.'

        lines = ['📋 **صف پخش**\n']
        for i, track in enumerate(tracks[:20]):  # Show max 20 tracks
            title = track.get('title', 'نامشخص') if isinstance(track, dict) else str(track)
            duration = track.get('duration', '??:??') if isinstance(track, dict) else ''
            position = i + 1

            if i == current_position:
                lines.append(f'▶️ **{position}.** {title} ({duration}) ← در حال پخش')
            else:
                lines.append(f'  {position}. {title} ({duration})')

        if len(tracks) > 20:
            lines.append(f'\n... و {len(tracks) - 20} آهنگ دیگر')

        return '\n'.join(lines)

    # ========================================
    # Security & Permissions
    # ========================================

    SEC_PERMISSION_DENIED = '🚫 شما دسترسی لازم برای این عملیات را ندارید.'
    SEC_BANNED = '🚫 شما مسدود شده‌اید و نمی‌توانید از این ربات استفاده کنید.'
    SEC_USER_NOT_FOUND = '❌ کاربر یافت نشد.'
    SEC_ROLE_NOT_FOUND = '❌ نقش مورد نظر یافت نشد.'
    SEC_CANNOT_MODIFY_SELF = '❌ نمی‌توانید نقش خود را تغییر دهید.'
    SEC_INSUFFICIENT_HIERARCHY = '🚫 شما نمی‌توانید این کاربر را مدیریت کنید.'
    SEC_ROLE_ASSIGNED = '✅ نقش "{role}" به کاربر {name} اختصاص یافت.'
    SEC_ROLE_ALREADY_ASSIGNED = '⚠️ این کاربر از قبل این نقش را دارد.'
    SEC_CANNOT_ASSIGN_OWNER = '❌ نقش مالک قابل اختصاص نیست.'
    SEC_SUSPICIOUS_ACTIVITY = '⚠️ فعالیت مشکوک شناسایی شد. لطفاً بعداً تلاش کنید.'
    SEC_NO_PERMISSIONS = '📋 شما هیچ دسترسی خاصی ندارید.'

    @staticmethod
    def sec_permissions_list(permissions: list) -> str:
        """Generate a permissions list message."""
        if not permissions:
            return Messages.SEC_NO_PERMISSIONS

        lines = ['📋 **دسترسی‌های شما**\n']
        for perm in permissions:
            label = perm.get('label', perm.get('name', 'نامشخص')) if isinstance(perm, dict) else str(perm)
            lines.append(f'  ✅ {label}')

        return '\n'.join(lines)

    @staticmethod
    def sec_roles_list(roles: list) -> str:
        """Generate a roles list message."""
        lines = ['🎭 **نقش‌های موجود**\n']
        for role in roles:
            if isinstance(role, dict):
                icon = role.get('icon', '👤')
                name = role.get('label', role.get('name', 'نامشخص'))
                level = role.get('level', 0)
                perm_count = role.get('permission_count', 0)
                lines.append(f'{icon} **{name}** (سطح: {level}، دسترسی‌ها: {perm_count})')
            else:
                lines.append(f'  • {role}')

        return '\n'.join(lines)

    @staticmethod
    def sec_user_info(user_dict: dict) -> str:
        """Generate a user info message with role and permissions."""
        name = user_dict.get('name', 'نامشخص')
        role_label = user_dict.get('role_label', 'کاربر')
        permissions = user_dict.get('permissions', [])

        lines = [
            '👤 **اطلاعات کاربر**\n',
            f'• **نام:** {name}',
            f'• **نقش:** {role_label}',
            f'• **تعداد دسترسی‌ها:** {len(permissions)}',
        ]

        if permissions:
            lines.append('\n📋 **دسترسی‌ها:**')
            for perm in permissions[:10]:
                if isinstance(perm, dict):
                    lines.append(f'  ✅ {perm.get("label", perm.get("name", "نامشخص"))}')
                else:
                    lines.append(f'  ✅ {perm}')
            if len(permissions) > 10:
                lines.append(f'  ... و {len(permissions) - 10} مورد دیگر')

        return '\n'.join(lines)
