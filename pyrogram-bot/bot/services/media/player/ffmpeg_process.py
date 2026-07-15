"""
ffmpeg_process.py

Async wrapper around FFmpeg subprocess.

This is the critical component for preventing memory leaks:
- Uses asyncio subprocess (no thread blocking)
- Captures stdout/stderr without buffering (avoids memory growth)
- Guarantees process termination on cleanup
- Limits stderr buffer size
- Provides proper resource disposal via async context manager

SOLID:
- Single Responsibility: only manages one FFmpeg process
- Open/Closed: can be extended for streaming output to different sinks
"""

import asyncio
import os
import signal
from typing import AsyncIterator, Optional

from bot.core.logger import logger
from bot.services.media.exceptions import (
    FFmpegNotAvailableError,
    FFmpegProcessError,
)


# Maximum bytes to buffer from stderr (for error messages)
# If FFmpeg produces more stderr, we truncate to avoid OOM
MAX_STDERR_BUFFER_BYTES = 16 * 1024  # 16 KB

# Time to wait for FFmpeg to exit gracefully before SIGKILL
GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS = 5.0

# Path to FFmpeg binary (can be overridden for testing)
FFMPEG_BINARY = os.environ.get('FFMPEG_BINARY', 'ffmpeg')
FFPROBE_BINARY = os.environ.get('FFPROBE_BINARY', 'ffprobe')


async def check_ffmpeg_available() -> bool:
    """
    Check if FFmpeg is installed and accessible.

    Returns:
        True if both ffmpeg and ffprobe are available
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            FFMPEG_BINARY, '-version',
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.wait()
        return proc.returncode == 0
    except (FileNotFoundError, OSError):
        return False


async def ensure_ffmpeg_available() -> None:
    """Raise an error if FFmpeg is not available."""
    if not await check_ffmpeg_available():
        raise FFmpegNotAvailableError()


class FFmpegProcess:
    """
    Async wrapper around a single FFmpeg subprocess.

    Features:
    - Reads stdout as a stream of bytes (for piping to voice chat)
    - Captures stderr with a size limit (prevents memory leak)
    - Guarantees cleanup on exit (process termination)
    - Supports graceful shutdown (SIGTERM → wait → SIGKILL)
    - Reports exit code and error messages

    Usage:
        async with FFmpegProcess(args) as proc:
            async for chunk in proc.read_stdout():
                send_to_voice_chat(chunk)

    Memory leak prevention:
    - stderr is read continuously and truncated
    - stdout is read in chunks (not buffered entirely)
    - process is always terminated on exit
    """

    def __init__(
        self,
        args: list[str],
        *,
        stdout_pipe: bool = True,
        stderr_capture: bool = True,
    ) -> None:
        """
        Args:
            args: FFmpeg command-line arguments (without the binary name)
            stdout_pipe: If True, capture stdout for streaming
            stderr_capture: If True, capture stderr (with size limit)
        """
        self._args = args
        self._stdout_pipe = stdout_pipe
        self._stderr_capture = stderr_capture

        self._process: Optional[asyncio.subprocess.Process] = None
        self._stderr_buffer: bytearray = bytearray()
        self._stderr_task: Optional[asyncio.Task[None]] = None
        self._stdout_task: Optional[asyncio.Task[None]] = None
        self._closed = False

    @property
    def args(self) -> list[str]:
        """The FFmpeg arguments."""
        return list(self._args)

    @property
    def is_running(self) -> bool:
        """Check if the process is still running."""
        return self._process is not None and self._process.returncode is None

    @property
    def return_code(self) -> Optional[int]:
        """Get the process exit code (None if still running)."""
        return self._process.returncode if self._process else None

    @property
    def stderr_output(self) -> str:
        """Get captured stderr output (truncated to MAX_STDERR_BUFFER_BYTES)."""
        return self._stderr_buffer.decode('utf-8', errors='replace')

    async def start(self) -> None:
        """Start the FFmpeg process."""
        if self._process is not None:
            raise RuntimeError('FFmpegProcess already started')

        logger.debug('Starting FFmpeg', args=self._args)

        # Build subprocess kwargs
        stdout = asyncio.subprocess.PIPE if self._stdout_pipe else asyncio.subprocess.DEVNULL
        stderr = asyncio.subprocess.PIPE if self._stderr_capture else asyncio.subprocess.DEVNULL

        try:
            self._process = await asyncio.create_subprocess_exec(
                FFMPEG_BINARY,
                *self._args,
                stdout=stdout,
                stderr=stderr,
                # Don't create a new process group — we want to manage it directly
            )
        except FileNotFoundError as e:
            raise FFmpegNotAvailableError() from e

        logger.info('FFmpeg process started', pid=self._process.pid)

        # Start background task to consume stderr (prevents buffer fill / deadlock)
        if self._stderr_capture and self._process.stderr:
            self._stderr_task = asyncio.create_task(self._consume_stderr())

    async def _consume_stderr(self) -> None:
        """
        Continuously read stderr to prevent the buffer from filling up.

        This is CRITICAL for memory leak prevention:
        - If we don't read stderr, the OS buffer fills and FFmpeg blocks
        - If we buffer everything in memory, long streams cause OOM
        - Solution: read continuously, keep only the last N bytes
        """
        if not self._process or not self._process.stderr:
            return

        try:
            while True:
                chunk = await self._process.stderr.read(4096)
                if not chunk:
                    break

                # Append to buffer, but truncate if too large
                if len(self._stderr_buffer) < MAX_STDERR_BUFFER_BYTES:
                    remaining_space = MAX_STDERR_BUFFER_BYTES - len(self._stderr_buffer)
                    self._stderr_buffer.extend(chunk[:remaining_space])
                # If buffer is full, we just discard the rest (prevents OOM)

        except asyncio.CancelledError:
            # Expected during shutdown
            pass
        except Exception as e:
            logger.warning('Error consuming FFmpeg stderr', error=str(e))

    async def read_stdout(self, chunk_size: int = 4096) -> AsyncIterator[bytes]:
        """
        Async generator that yields stdout chunks.

        This allows streaming output to a voice chat without
        loading the entire output into memory.

        Args:
            chunk_size: Bytes per chunk (default 4KB)

        Yields:
            Bytes chunks from FFmpeg stdout
        """
        if not self._process or not self._process.stdout:
            return

        try:
            while True:
                chunk = await self._process.stdout.read(chunk_size)
                if not chunk:
                    break
                yield chunk
        except asyncio.CancelledError:
            # Expected when the consumer stops reading
            pass

    async def wait(self) -> int:
        """
        Wait for the process to exit.

        Returns:
            Process exit code
        """
        if not self._process:
            raise RuntimeError('FFmpegProcess not started')

        code = await self._process.wait()

        # Wait for stderr consumer to finish
        if self._stderr_task:
            try:
                await asyncio.wait_for(self._stderr_task, timeout=2.0)
            except asyncio.TimeoutError:
                self._stderr_task.cancel()

        return code

    async def wait_with_timeout(self, timeout: float) -> int:
        """Wait for the process to exit, with a timeout."""
        try:
            return await asyncio.wait_for(self.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            await self.terminate()
            raise FFmpegProcessError(
                f'FFmpeg did not exit within {timeout}s',
                return_code=None,
            )

    async def terminate(self) -> None:
        """
        Gracefully terminate the FFmpeg process.

        Sequence:
        1. Send SIGTERM (graceful)
        2. Wait up to GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS
        3. If still running, send SIGKILL (force)
        4. Wait for process to exit
        """
        if not self._process or self._closed:
            return

        if self._process.returncode is not None:
            # Already exited
            self._closed = True
            return

        pid = self._process.pid
        logger.info('Terminating FFmpeg process', pid=pid)

        # Step 1: SIGTERM
        try:
            self._process.send_signal(signal.SIGTERM)
        except ProcessLookupError:
            # Process already exited
            self._closed = True
            return

        # Step 2: Wait for graceful exit
        try:
            await asyncio.wait_for(
                self._process.wait(),
                timeout=GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS,
            )
            logger.info('FFmpeg exited gracefully', pid=pid, code=self._process.returncode)
        except asyncio.TimeoutError:
            # Step 3: SIGKILL
            logger.warning('FFmpeg did not exit gracefully, sending SIGKILL', pid=pid)
            try:
                self._process.kill()
            except ProcessLookupError:
                pass

            # Step 4: Wait for kill
            try:
                await asyncio.wait_for(self._process.wait(), timeout=2.0)
            except asyncio.TimeoutError:
                logger.error('FFmpeg process refused to die', pid=pid)

        self._closed = True

        # Cancel stderr consumer
        if self._stderr_task and not self._stderr_task.done():
            self._stderr_task.cancel()
            try:
                await self._stderr_task
            except asyncio.CancelledError:
                pass

    async def __aenter__(self) -> 'FFmpegProcess':
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Ensure the process is always cleaned up."""
        await self.terminate()
