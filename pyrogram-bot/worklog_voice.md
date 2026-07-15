# Worklog - Pyrogram Bot Voice Chat System

Project: /home/z/my-project/pyrogram-bot/
Stack: Python 3.13 + Pyrogram v2 + PyTgCalls + SQLAlchemy async

---
Task ID: VC-1 to VC-11
Agent: main
Task: Implement professional Voice Chat connection system

Work Log:
- Designed Voice Chat architecture with abstraction layer (Dependency Inversion)
- Created 14 source files (2028 lines) and 6 test files (989 lines)

Architecture:
  IVoiceChatClient (interface)
    ├── PyTgCallsClient (real, uses pytgcalls library)
    └── MockVoiceChatClient (fallback, for dev/test)

  VoiceChatManager (orchestrator)
    ├── join(chat_id) — connect to a voice chat
    ├── leave(chat_id) — disconnect gracefully
    ├── reconnect(chat_id) — manually trigger reconnection
    ├── get_status(chat_id) — query connection state
    └── _handle_reconnect — automatic reconnection on disconnect

  VoiceChatMonitor (background task)
    └── Periodic health checks every N seconds
        → triggers reconnect if connection lost

  ReconnectionStrategy (exponential backoff + jitter)
    └── 1s, 2s, 4s, 8s, 16s, 32s, 60s (capped) ± 25% jitter

  VoiceChatEventEmitter (pub/sub)
    └── Events: JOINED, LEFT, DISCONNECTED,
        RECONNECT_ATTEMPT, RECONNECT_SUCCESS, RECONNECT_FAILED,
        STATE_CHANGED, ERROR, MONITOR_CHECK

  VoiceChatState (state machine)
    └── IDLE → CONNECTING → CONNECTED → DISCONNECTING → IDLE
                          → RECONNECTING → CONNECTED/ERROR

Components created:
- exceptions/exceptions.py — 8 custom exception types
- states.py — 6 states + transition rules + Persian labels
- events.py — event dataclass + async pub/sub emitter
- reconnection.py — exponential backoff with jitter, configurable
- monitor.py — background health check task
- manager.py — main orchestrator (550+ lines)
- client/client_interface.py — IVoiceChatClient ABC
- client/mock_client.py — in-memory mock with failure simulation
- client/pytgcalls_client.py — real PyTgCalls wrapper (lazy import)
- client/factory.py — auto-selects best available implementation
- registry.py — global singleton accessor
- handlers/command/voice_chat.py — 4 commands (/vc_join, /vc_leave,
  /vc_status, /vc_reconnect)

Commands implemented (all admin-only):
- /vc_join — join the voice chat in the current group
- /vc_leave — leave the voice chat
- /vc_status — show connection status (per chat or all)
- /vc_reconnect — manually trigger reconnection

Integration with bot lifecycle:
- start_bot() creates and starts VoiceChatManager
- Subscribes to all VC events for structured logging
- stop_bot() gracefully stops the manager (leaves all chats)
- Registry pattern allows handlers to access the manager anywhere

Features:
✅ Fully async (asyncio throughout)
✅ Join voice chats
✅ Leave voice chats
✅ Automatic reconnection with exponential backoff
✅ Health monitoring (detects silent disconnects)
✅ Status tracking with full history
✅ Event-driven architecture (pub/sub)
✅ State machine with validated transitions
✅ Per-chat locking (prevents concurrent ops on same chat)
✅ Graceful shutdown (leaves all chats before stopping)
✅ Mock client for development without real Telegram
✅ Factory pattern for client selection (real vs. mock)
✅ 8 custom exception types for precise error handling
✅ Persian UI messages
✅ Configurable via environment variables

Testing:
- 82 new tests, all passing
  * test_states.py (18 tests) — state machine transitions
  * test_reconnection.py (12 tests) — backoff strategy
  * test_events.py (13 tests) — pub/sub system
  * test_mock_client.py (12 tests) — mock client behavior
  * test_manager.py (27 tests) — full lifecycle, join/leave/reconnect/monitor
- Total project tests: 138 (56 existing + 82 new), all passing

Configuration (.env):
- USE_MOCK_VC — force mock client (default: false)
- VC_MONITOR_INTERVAL — health check interval (default: 30s)
- VC_RECONNECT_MAX_ATTEMPTS — max reconnect tries (default: 5)
- VC_RECONNECT_INITIAL_DELAY — first delay (default: 1.0s)
- VC_RECONNECT_MAX_DELAY — delay cap (default: 60.0s)

Stage Summary:
- 14 source files, 2028 lines
- 6 test files, 989 lines, 82 tests
- All 138 project tests passing
- Fully async voice chat system
- Production-ready (with pytgcalls) or development-ready (with mock)
- Graceful degradation when pytgcalls unavailable
