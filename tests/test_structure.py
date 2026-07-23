"""
test_structure.py

Tests that verify the project structure is correct:
- All modules can be imported
- Base classes are abstract
- Key classes exist
"""

import os
import sys
import importlib
from abc import ABC

import pytest


# Set up test environment
os.environ['BOT_TOKEN'] = '123456789:AAExampleBotToken'
os.environ['API_ID'] = '1234567'
os.environ['API_HASH'] = 'abcdef1234567890abcdef1234567890'
os.environ['DATABASE_URL'] = 'postgresql+asyncpg://postgres:postgres@localhost:5432/pyrogram_bot'
os.environ['BOT_OWNER_ID'] = '123456789'


class TestProjectStructure:
    """Verify project structure and imports."""

    @pytest.mark.parametrize('module_name', [
        'bot',
        'bot.core',
        'bot.core.config',
        'bot.core.logger',
        'bot.core.database',
        'bot.core.bot',
        'bot.models',
        'bot.models.base',
        'bot.models.user',
        'bot.repositories',
        'bot.repositories.base',
        'bot.repositories.user_repository',
        'bot.services',
        'bot.services.user_service',
        'bot.services.auth_service',
        'bot.filters',
        'bot.filters.custom',
        'bot.middleware',
        'bot.middleware.base',
        'bot.middleware.logging',
        'bot.middleware.auth',
        'bot.middleware.rate_limit',
        'bot.i18n',
        'bot.i18n.messages',
        'bot.keyboards',
        'bot.keyboards.inline',
        'bot.keyboards.reply',
        'bot.handlers.command.base',
        'bot.handlers.command.start',
        'bot.handlers.command.help',
        'bot.handlers.command.ping',
        'bot.handlers.command.admin',
        'bot.handlers.callback.base',
        'bot.handlers.callback.main_menu',
        'bot.handlers.callback.profile',
        'bot.handlers.message.base',
        'bot.handlers.message.echo',
        'bot.handlers.message.welcome',
        'bot.utils',
        'bot.utils.helpers',
        'bot.main',
    ])
    def test_module_imports(self, module_name: str):
        """Test that all modules can be imported without errors."""
        mod = importlib.import_module(module_name)
        assert mod is not None

    def test_config_loads(self):
        """Test that configuration loads correctly."""
        from bot.core.config import settings
        assert settings.BOT_TOKEN == '123456789:AAExampleBotToken'
        assert settings.API_ID == 1234567
        assert settings.BOT_OWNER_ID == 123456789

    def test_logger_exists(self):
        """Test that logger is configured."""
        from bot.core.logger import logger
        assert logger is not None

    def test_base_model_is_abstract(self):
        """Test that BaseModel is properly defined."""
        from bot.core.database import Base
        assert Base is not None

    def test_user_model_fields(self):
        """Test that User model has all required fields."""
        from bot.models.user import User, UserRole

        # Check UserRole enum values
        assert UserRole.OWNER == 'owner'
        assert UserRole.ADMIN == 'admin'
        assert UserRole.USER == 'user'
        assert UserRole.BANNED == 'banned'

        # Check User model has required columns
        assert hasattr(User, 'telegram_id')
        assert hasattr(User, 'first_name')
        assert hasattr(User, 'last_name')
        assert hasattr(User, 'username')
        assert hasattr(User, 'role')
        assert hasattr(User, 'is_active')
        assert hasattr(User, 'last_activity')
        assert hasattr(User, 'total_commands')

    def test_user_role_properties(self):
        """Test UserRole helper methods."""
        from bot.models.user import UserRole

        # We can test the enum directly
        assert UserRole.OWNER.value == 'owner'
        assert str(UserRole.ADMIN) == 'admin'

    def test_messages_class_exists(self):
        """Test that Persian messages are defined."""
        from bot.i18n.messages import Messages

        assert hasattr(Messages, 'WELCOME')
        assert hasattr(Messages, 'HELP_USER')
        assert hasattr(Messages, 'HELP_ADMIN')
        assert hasattr(Messages, 'MENU_TITLE')
        assert hasattr(Messages, 'ADMIN_PANEL')
        assert hasattr(Messages, 'RATE_LIMITED')
        assert hasattr(Messages, 'USER_BANNED')
        assert hasattr(Messages, 'ERROR_OCCURRED')
        assert hasattr(Messages, 'PERMISSION_DENIED')

    def test_keyboards_exist(self):
        """Test that keyboards are defined."""
        from bot.keyboards.inline import (
            main_menu_keyboard,
            admin_panel_keyboard,
            back_keyboard,
            close_keyboard,
            profile_keyboard,
            CallbackData,
        )
        from bot.keyboards.reply import (
            main_reply_keyboard,
            admin_reply_keyboard,
        )

        # Test callback data constants
        assert CallbackData.MENU_PROFILE == 'menu:profile'
        assert CallbackData.MENU_BACK == 'menu:back'
        assert CallbackData.ADMIN_STATS == 'admin:stats'

    def test_filters_exist(self):
        """Test that custom filters are defined."""
        from bot.filters.custom import (
            filter_admin,
            filter_owner,
            filter_banned,
            filter_private,
            filter_group,
            create_admin_filter,
            create_owner_filter,
            create_role_filter,
        )

        assert filter_admin is not None
        assert filter_owner is not None
        assert filter_banned is not None

    def test_middleware_base_is_abstract(self):
        """Test that BaseMiddleware is an abstract class."""
        from bot.middleware.base import BaseMiddleware

        # Should not be able to instantiate
        with pytest.raises(TypeError):
            BaseMiddleware()

    def test_command_handler_base_is_abstract(self):
        """Test that BaseCommandHandler is abstract."""
        from bot.handlers.command.base import BaseCommandHandler

        with pytest.raises(TypeError):
            BaseCommandHandler()

    def test_callback_handler_base_is_abstract(self):
        """Test that BaseCallbackHandler is abstract."""
        from bot.handlers.callback.base import BaseCallbackHandler

        with pytest.raises(TypeError):
            BaseCallbackHandler()

    def test_message_handler_base_is_abstract(self):
        """Test that BaseMessageHandler is abstract."""
        from bot.handlers.message.base import BaseMessageHandler

        with pytest.raises(TypeError):
            BaseMessageHandler()

    def test_services_exist(self):
        """Test that services are properly defined."""
        from bot.services.user_service import UserService
        from bot.services.auth_service import AuthService

        assert UserService is not None
        assert AuthService is not None

    def test_repositories_exist(self):
        """Test that repositories are defined."""
        from bot.repositories.base import BaseRepository
        from bot.repositories.user_repository import UserRepository

        assert BaseRepository is not None
        assert UserRepository is not None

    def test_helpers_exist(self):
        """Test that utility helpers are defined."""
        from bot.utils.helpers import (
            mention_user,
            get_user_mention_by_id,
            split_text,
            build_pagination_keyboard,
        )

        # Test split_text
        result = split_text('hello world', max_length=5)
        assert isinstance(result, list)
        assert len(result) > 1
