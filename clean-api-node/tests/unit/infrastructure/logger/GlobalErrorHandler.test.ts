/**
 * GlobalErrorHandler unit tests.
 *
 * Verifies that uncaughtException and unhandledRejection are handled
 * with proper logging, and that the process shuts down correctly.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { GlobalErrorHandler } from '../../../../src/infrastructure/logger/GlobalErrorHandler.js';
import type { ILogger, LogMetadata } from '../../../../src/application/ports/ILogger.js';

function createMockLogger(): ILogger {
  const logger: Partial<ILogger> = {
    trace: vi.fn(),
    debug: vi.fn(),
    info: vi.fn(),
    warn: vi.fn(),
    error: vi.fn(),
    fatal: vi.fn(),
    child: vi.fn().mockReturnThis(),
    forCategory: vi.fn().mockReturnThis()
  };
  return logger as ILogger;
}

describe('GlobalErrorHandler', () => {
  let mockLogger: ILogger;
  let handler: GlobalErrorHandler;
  const originalListeners = {
    uncaughtException: process.listeners('uncaughtException'),
    unhandledRejection: process.listeners('unhandledRejection'),
    warning: process.listeners('warning')
  };

  beforeEach(() => {
    mockLogger = createMockLogger();
    // Remove existing listeners to start clean
    process.removeAllListeners('uncaughtException');
    process.removeAllListeners('unhandledRejection');
    process.removeAllListeners('warning');
  });

  afterEach(() => {
    handler?.unregister();
    // Restore original listeners
    process.removeAllListeners('uncaughtException');
    process.removeAllListeners('unhandledRejection');
    process.removeAllListeners('warning');
    originalListeners.uncaughtException.forEach((l) => process.on('uncaughtException', l));
    originalListeners.unhandledRejection.forEach((l) => process.on('unhandledRejection', l));
    originalListeners.warning.forEach((l) => process.on('warning', l));
  });

  it('should register handlers on the process', () => {
    handler = new GlobalErrorHandler({ logger: mockLogger, exitOnUncaught: false });
    handler.register();

    expect(process.listenerCount('uncaughtException')).toBeGreaterThan(0);
    expect(process.listenerCount('unhandledRejection')).toBeGreaterThan(0);
    expect(process.listenerCount('warning')).toBeGreaterThan(0);
  });

  it('should not register twice if register() is called multiple times', () => {
    handler = new GlobalErrorHandler({ logger: mockLogger, exitOnUncaught: false });
    handler.register();
    const count1 = process.listenerCount('uncaughtException');

    handler.register();
    const count2 = process.listenerCount('uncaughtException');

    expect(count2).toBe(count1);
  });

  it('should log uncaughtException at FATAL level', () => {
    handler = new GlobalErrorHandler({ logger: mockLogger, exitOnUncaught: false });
    handler.register();

    const error = new Error('Uncaught!');
    process.emit('uncaughtException', error);

    expect(mockLogger.fatal).toHaveBeenCalledTimes(1);
    const call = (mockLogger.fatal as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(call[0]).toBe('Uncaught exception');
    expect(call[1].error).toBe(error);
    expect(call[1].category).toBe('system');
    expect(call[1].memoryUsage).toBeDefined();
  });

  it('should log unhandledRejection at ERROR level', () => {
    handler = new GlobalErrorHandler({ logger: mockLogger, exitOnUncaught: false });
    handler.register();

    const error = new Error('Unhandled rejection!');
    process.emit('unhandledRejection', error);

    expect(mockLogger.error).toHaveBeenCalledTimes(1);
    const call = (mockLogger.error as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(call[0]).toBe('Unhandled promise rejection');
    expect(call[1].error).toBeInstanceOf(Error);
  });

  it('should handle non-Error rejection reasons', () => {
    handler = new GlobalErrorHandler({ logger: mockLogger, exitOnUncaught: false });
    handler.register();

    process.emit('unhandledRejection', 'string reason');

    expect(mockLogger.error).toHaveBeenCalledTimes(1);
    const call = (mockLogger.error as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(call[1].error).toBeInstanceOf(Error);
    expect((call[1].error as Error).message).toBe('string reason');
  });

  it('should log Node.js process warnings at WARN level', () => {
    handler = new GlobalErrorHandler({ logger: mockLogger, exitOnUncaught: false });
    handler.register();

    const warning = new Error('DeprecationWarning: something is deprecated');
    process.emit('warning', warning);

    expect(mockLogger.warn).toHaveBeenCalledTimes(1);
    const call = (mockLogger.warn as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(call[0]).toBe('Node.js process warning');
  });

  it('should call onShutdown callback when shutting down', async () => {
    const onShutdown = vi.fn().mockResolvedValue(undefined);
    const exitSpy = vi.spyOn(process, 'exit').mockImplementation((() => {
      // Don't actually exit
    }) as never);

    handler = new GlobalErrorHandler({
      logger: mockLogger,
      onShutdown,
      exitOnUncaught: true
    });
    handler.register();

    process.emit('uncaughtException', new Error('Fatal!'));

    // Wait for async shutdown
    await new Promise((resolve) => setTimeout(resolve, 200));

    expect(onShutdown).toHaveBeenCalledTimes(1);
    expect(onShutdown.mock.calls[0][0]).toBe('uncaughtException');
    expect(exitSpy).toHaveBeenCalledWith(1);

    exitSpy.mockRestore();
  });

  it('should include memory usage in uncaughtException logs', () => {
    handler = new GlobalErrorHandler({ logger: mockLogger, exitOnUncaught: false });
    handler.register();

    process.emit('uncaughtException', new Error('Fatal!'));

    const call = (mockLogger.fatal as ReturnType<typeof vi.fn>).mock.calls[0];
    const meta = call[1] as LogMetadata;
    const mem = meta.memoryUsage as Record<string, number>;
    expect(mem).toBeDefined();
    expect(typeof mem.rssMb).toBe('number');
    expect(typeof mem.heapUsedMb).toBe('number');
    expect(typeof mem.heapTotalMb).toBe('number');
  });

  it('should unregister handlers when unregister() is called', () => {
    handler = new GlobalErrorHandler({ logger: mockLogger, exitOnUncaught: false });
    handler.register();
    const countAfterRegister = process.listenerCount('uncaughtException');

    handler.unregister();
    const countAfterUnregister = process.listenerCount('uncaughtException');

    expect(countAfterUnregister).toBeLessThan(countAfterRegister);
  });
});
