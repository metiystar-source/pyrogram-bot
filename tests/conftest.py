"""
conftest.py

Pytest configuration: sets up environment variables before any imports.
"""

import os

# Set up test environment BEFORE any bot.* imports
# Use direct assignment (not setdefault) to override any system env vars
os.environ['BOT_TOKEN'] = '123456789:AAExampleBotToken'
os.environ['API_ID'] = '1234567'
os.environ['API_HASH'] = 'abcdef1234567890abcdef1234567890'
os.environ['DATABASE_URL'] = 'postgresql+asyncpg://postgres:postgres@localhost:5432/test_bot'
os.environ['BOT_OWNER_ID'] = '123456789'
os.environ['USE_MOCK_VC'] = 'true'
os.environ['LOG_LEVEL'] = 'WARNING'  # Reduce log noise in tests
