"""
factory.py

Factory for creating the appropriate IVoiceChatClient implementation.

Selection logic:
1. If pytgcalls is installed AND USE_MOCK_VC env is not set → PyTgCallsClient
2. If pytgcalls is NOT installed OR USE_MOCK_VC=true → MockVoiceChatClient

This keeps the VoiceChatManager completely agnostic to the implementation.

SOLID:
- Single Responsibility: only creates voice chat clients
- Open/Closed: new implementations can be added without modifying consumers
"""

import os
from typing import Optional

from bot.core.logger import logger
from bot.services.voice.client.client_interface import IVoiceChatClient
from bot.services.voice.client.mock_client import MockVoiceChatClient
from bot.services.voice.client.pytgcalls_client import PyTgCallsClient, _is_pytgcalls_available


def create_voice_chat_client(
    force_mock: bool = False,
) -> IVoiceChatClient:
    """
    Create the best available voice chat client.

    Args:
        force_mock: If True, always return a MockVoiceChatClient.
                    Useful for testing.

    Returns:
        An IVoiceChatClient implementation
    """
    # Check env variable
    use_mock_env = os.environ.get('USE_MOCK_VC', '').lower() in ('1', 'true', 'yes')

    if force_mock or use_mock_env:
        logger.info('Using MockVoiceChatClient (forced or USE_MOCK_VC=true)')
        return MockVoiceChatClient(simulate_failures=False)

    # Try to use the real PyTgCalls client
    if _is_pytgcalls_available():
        try:
            logger.info('Using PyTgCallsClient (real implementation)')
            return PyTgCallsClient()
        except Exception as e:
            logger.warning(
                'PyTgCallsClient initialization failed, falling back to Mock',
                error=str(e),
            )
            return MockVoiceChatClient(simulate_failures=False)

    # Fall back to mock
    logger.warning(
        'pytgcalls is not installed. Using MockVoiceChatClient. '
        'Install with: pip install pytgcalls tgcalls'
    )
    return MockVoiceChatClient(simulate_failures=False)
