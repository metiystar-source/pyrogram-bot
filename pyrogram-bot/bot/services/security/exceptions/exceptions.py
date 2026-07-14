"""
exceptions.py

Security-related exceptions.

SOLID:
- Single Responsibility: each exception represents one security violation
- Open/Closed: new exceptions can be added without modifying existing ones
"""


class SecurityError(Exception):
    """Base exception for all security errors."""

    def __init__(self, message: str, user_id: int | None = None) -> None:
        super().__init__(message)
        self.user_id = user_id
        self.message = message


class PermissionDeniedError(SecurityError):
    """Raised when a user lacks a required permission."""

    def __init__(
        self,
        user_id: int,
        permission: str,
        role: str = 'user',
    ) -> None:
        self.permission = permission
        self.role = role
        super().__init__(
            f'کاربر {user_id} با نقش {role} دسترسی {permission} ندارد',
            user_id,
        )


class UserBannedError(SecurityError):
    """Raised when a banned user tries to use the bot."""

    def __init__(self, user_id: int) -> None:
        super().__init__(f'کاربر {user_id} مسدود شده است', user_id)


class UserNotFoundError(SecurityError):
    """Raised when a user is not found in the database."""

    def __init__(self, user_id: int) -> None:
        super().__init__(f'کاربر {user_id} یافت نشد', user_id)


class RoleNotFoundError(SecurityError):
    """Raised when a role name is not recognized."""

    def __init__(self, role_name: str) -> None:
        super().__init__(f'نقش "{role_name}" وجود ندارد')


class RoleAssignmentError(SecurityError):
    """Raised when a role cannot be assigned to a user."""

    def __init__(self, user_id: int, role_name: str, reason: str) -> None:
        super().__init__(
            f'نمی‌توان نقش {role_name} را به کاربر {user_id} اختصاص داد: {reason}',
            user_id,
        )


class InsufficientHierarchyError(SecurityError):
    """Raised when a user tries to manage someone with equal or higher role."""

    def __init__(self, manager_id: int, target_id: int) -> None:
        super().__init__(
            f'کاربر {manager_id} نمی‌تواند کاربر {target_id} را مدیریت کند '
            f'(سلسله مراتب ناکافی)',
            manager_id,
        )


class SelfModificationError(SecurityError):
    """Raised when a user tries to modify their own role."""

    def __init__(self, user_id: int) -> None:
        super().__init__(
            f'کاربر {user_id} نمی‌تواند نقش خود را تغییر دهد',
            user_id,
        )


class ProtectedRoleError(SecurityError):
    """Raised when trying to modify a protected role's permissions."""

    def __init__(self, role_name: str) -> None:
        super().__init__(f'نقش {role_name} محافظت شده و قابل تغییر نیست')


class RateLimitExceededError(SecurityError):
    """Raised when a user exceeds the rate limit."""

    def __init__(self, user_id: int, limit: int, window: int) -> None:
        super().__init__(
            f'کاربر {user_id} محدودیت نرخ ({limit} درخواست در {window} ثانیه) را رد کرد',
            user_id,
        )


class SuspiciousActivityError(SecurityError):
    """Raised when suspicious activity is detected."""

    def __init__(self, user_id: int, activity: str) -> None:
        super().__init__(
            f'فعالیت مشکوک از کاربر {user_id}: {activity}',
            user_id,
        )
