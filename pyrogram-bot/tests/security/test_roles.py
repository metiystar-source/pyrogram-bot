"""
test_roles.py

Tests for role definitions and hierarchy.
"""

import pytest
from bot.services.security.permissions import Permission, ALL_PERMISSIONS
from bot.services.security.roles import (
    RoleDefinition,
    ROLE_OWNER,
    ROLE_ADMIN,
    ROLE_MODERATOR,
    ROLE_PREMIUM,
    ROLE_USER,
    ROLE_BANNED,
    BUILTIN_ROLES,
    ROLE_HIERARCHY,
    get_role,
    get_role_by_level,
    get_roles_above_level,
    get_assignable_roles,
    is_higher_or_equal,
    can_manage,
)


class TestRoleDefinitions:

    def test_owner_has_all_permissions(self):
        assert ROLE_OWNER.permissions == ALL_PERMISSIONS

    def test_owner_is_not_assignable(self):
        assert ROLE_OWNER.is_assignable is False

    def test_owner_level_is_highest(self):
        assert ROLE_OWNER.level == 100

    def test_admin_has_management_permissions(self):
        assert Permission.BAN_USER in ROLE_ADMIN.permissions
        assert Permission.PROMOTE_ADMIN in ROLE_ADMIN.permissions
        assert Permission.VIEW_STATS in ROLE_ADMIN.permissions

    def test_admin_does_not_have_owner_only(self):
        assert Permission.OWNER_ONLY not in ROLE_ADMIN.permissions
        assert Permission.SHUTDOWN_BOT not in ROLE_ADMIN.permissions
        assert Permission.MANAGE_PERMISSIONS not in ROLE_ADMIN.permissions

    def test_moderator_has_queue_permissions(self):
        assert Permission.QUEUE_ADD in ROLE_MODERATOR.permissions
        assert Permission.QUEUE_SKIP in ROLE_MODERATOR.permissions
        assert Permission.VC_JOIN in ROLE_MODERATOR.permissions

    def test_moderator_does_not_have_ban(self):
        assert Permission.BAN_USER not in ROLE_MODERATOR.permissions
        assert Permission.PROMOTE_ADMIN not in ROLE_MODERATOR.permissions

    def test_premium_has_media_permissions(self):
        assert Permission.PLAY_MEDIA in ROLE_PREMIUM.permissions
        assert Permission.QUEUE_VOLUME in ROLE_PREMIUM.permissions
        assert Permission.VC_JOIN in ROLE_PREMIUM.permissions

    def test_premium_does_not_have_management(self):
        assert Permission.BAN_USER not in ROLE_PREMIUM.permissions
        assert Permission.VIEW_USERS not in ROLE_PREMIUM.permissions

    def test_user_has_basic_permissions_only(self):
        assert Permission.USE_BOT in ROLE_USER.permissions
        assert Permission.VIEW_STATUS in ROLE_USER.permissions
        assert Permission.PLAY_MEDIA not in ROLE_USER.permissions
        assert Permission.QUEUE_ADD not in ROLE_USER.permissions

    def test_banned_has_no_permissions(self):
        assert len(ROLE_BANNED.permissions) == 0

    def test_all_roles_have_icons(self):
        for role in ROLE_HIERARCHY:
            assert len(role.icon) > 0

    def test_all_roles_have_labels(self):
        for role in ROLE_HIERARCHY:
            assert len(role.label_fa) > 0


class TestRoleHierarchy:

    def test_hierarchy_is_ordered(self):
        levels = [r.level for r in ROLE_HIERARCHY]
        assert levels == sorted(levels, reverse=True)

    def test_owner_is_highest(self):
        assert ROLE_HIERARCHY[0] == ROLE_OWNER

    def test_banned_is_lowest(self):
        assert ROLE_HIERARCHY[-1] == ROLE_BANNED

    def test_level_ordering(self):
        assert ROLE_OWNER.level > ROLE_ADMIN.level
        assert ROLE_ADMIN.level > ROLE_MODERATOR.level
        assert ROLE_MODERATOR.level > ROLE_PREMIUM.level
        assert ROLE_PREMIUM.level > ROLE_USER.level
        assert ROLE_USER.level > ROLE_BANNED.level


class TestRoleHelpers:

    def test_get_role_by_name(self):
        assert get_role('owner') == ROLE_OWNER
        assert get_role('admin') == ROLE_ADMIN
        assert get_role('user') == ROLE_USER
        assert get_role('banned') == ROLE_BANNED

    def test_get_role_case_insensitive(self):
        assert get_role('OWNER') == ROLE_OWNER
        assert get_role('Admin') == ROLE_ADMIN

    def test_get_role_unknown_returns_none(self):
        assert get_role('unknown_role') is None

    def test_get_role_by_level(self):
        assert get_role_by_level(100) == ROLE_OWNER
        assert get_role_by_level(80) == ROLE_ADMIN
        assert get_role_by_level(50) == ROLE_MODERATOR
        assert get_role_by_level(10) == ROLE_USER
        assert get_role_by_level(0) == ROLE_BANNED

    def test_get_role_by_level_between(self):
        # Between admin (80) and moderator (50) → should return moderator
        assert get_role_by_level(60) == ROLE_MODERATOR

    def test_get_roles_above_level(self):
        roles = get_roles_above_level(50)
        assert ROLE_OWNER in roles
        assert ROLE_ADMIN in roles
        assert ROLE_MODERATOR not in roles

    def test_get_assignable_roles(self):
        assignable = get_assignable_roles()
        assert ROLE_OWNER not in assignable  # Owner not assignable
        assert ROLE_ADMIN in assignable
        assert ROLE_USER in assignable
        assert ROLE_BANNED not in assignable  # Banned excluded


class TestIsHigherOrEqual:

    def test_owner_is_higher_than_admin(self):
        assert is_higher_or_equal('owner', 'admin') is True

    def test_admin_is_higher_than_user(self):
        assert is_higher_or_equal('admin', 'user') is True

    def test_user_is_not_higher_than_admin(self):
        assert is_higher_or_equal('user', 'admin') is False

    def test_same_role_is_higher_or_equal(self):
        assert is_higher_or_equal('admin', 'admin') is True

    def test_unknown_role_returns_false(self):
        assert is_higher_or_equal('unknown', 'admin') is False


class TestCanManage:

    def test_owner_can_manage_admin(self):
        assert can_manage('owner', 'admin') is True

    def test_owner_can_manage_everyone(self):
        assert can_manage('owner', 'admin') is True
        assert can_manage('owner', 'moderator') is True
        assert can_manage('owner', 'user') is True
        assert can_manage('owner', 'banned') is True

    def test_admin_can_manage_moderator(self):
        assert can_manage('admin', 'moderator') is True

    def test_admin_can_manage_user(self):
        assert can_manage('admin', 'user') is True

    def test_admin_cannot_manage_owner(self):
        assert can_manage('admin', 'owner') is False

    def test_admin_cannot_manage_admin(self):
        assert can_manage('admin', 'admin') is False

    def test_moderator_cannot_manage_admin(self):
        assert can_manage('moderator', 'admin') is False

    def test_user_cannot_manage_anyone(self):
        assert can_manage('user', 'admin') is False
        assert can_manage('user', 'moderator') is False

    def test_banned_cannot_manage_anyone(self):
        assert can_manage('banned', 'user') is False


class TestRoleDefinition:

    def test_has_permission(self):
        assert ROLE_ADMIN.has_permission(Permission.BAN_USER) is True
        assert ROLE_USER.has_permission(Permission.BAN_USER) is False

    def test_has_any_permission(self):
        assert ROLE_ADMIN.has_any_permission(frozenset({Permission.BAN_USER, Permission.QUEUE_ADD})) is True
        assert ROLE_USER.has_any_permission(frozenset({Permission.BAN_USER, Permission.QUEUE_ADD})) is False

    def test_has_all_permissions(self):
        perms = frozenset({Permission.USE_BOT, Permission.VIEW_STATUS})
        assert ROLE_USER.has_all_permissions(perms) is True
        assert ROLE_USER.has_all_permissions(frozenset({Permission.USE_BOT, Permission.BAN_USER})) is False

    def test_role_is_frozen(self):
        with pytest.raises(Exception):
            ROLE_ADMIN.name = 'changed'  # type: ignore
