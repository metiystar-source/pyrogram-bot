/**
 * LogContext.ts
 *
 * Async-local-storage-based log context for request tracing.
 *
 * Purpose:
 * - Maintains a per-request context (requestId, userId, etc.) without
 *   having to pass it explicitly through every function call
 * - Uses Node.js AsyncLocalStorage (zero-overhead, async-safe)
 * - Automatically propagates across async boundaries (await, Promise.then, etc.)
 *
 * Usage:
 *   // In middleware: set up context for the request
 *   logContext.run({ requestId: 'abc-123' }, () => {
 *     // Anywhere inside this callback (even after awaits):
 *     const ctx = logContext.get(); // { requestId: 'abc-123' }
 *   });
 *
 * SOLID:
 * - Single Responsibility: only manages per-request log context
 * - Open/Closed: context fields can be extended without modifying callers
 */

import { AsyncLocalStorage } from 'node:async_hooks';
import type { LogMetadata } from '../../application/ports/ILogger.js';

export interface LogContextData {
  /** Unique request ID (set by RequestId middleware) */
  requestId?: string;

  /** Authenticated user ID (set by auth middleware) */
  userId?: string;

  /** Session ID (if applicable) */
  sessionId?: string;

  /** Trace ID for distributed tracing (OpenTelemetry-compatible) */
  traceId?: string;

  /** Span ID for distributed tracing */
  spanId?: string;

  /** IP address of the client */
  ip?: string;

  /** User-Agent of the client */
  userAgent?: string;

  /** Any additional context fields */
  [key: string]: unknown;
}

// Singleton AsyncLocalStorage instance for the entire app
const asyncLocalStorage = new AsyncLocalStorage<LogContextData>();

/**
 * Log context manager.
 * Provides per-request context that is automatically propagated
 * across async boundaries.
 */
export const logContext = {
  /**
   * Run a function within a new log context.
   * All logs inside the function (and its async descendants) will
   * automatically include the context fields.
   */
  run<T>(context: LogContextData, fn: () => T): T {
    return asyncLocalStorage.run(context, fn);
  },

  /**
   * Get the current log context (if any).
   * Returns an empty object if not inside a run() call.
   */
  get(): LogContextData {
    return asyncLocalStorage.getStore() ?? {};
  },

  /**
   * Update the current context with new fields.
   * No-op if not inside a run() call.
   */
  update(fields: Partial<LogContextData>): void {
    const store = asyncLocalStorage.getStore();
    if (store) {
      Object.assign(store, fields);
    }
  },

  /**
   * Check if a context is currently active.
   */
  isActive(): boolean {
    return asyncLocalStorage.getStore() !== undefined;
  },

  /**
   * Get the current context as LogMetadata (for binding to child loggers).
   */
  toMetadata(): LogMetadata {
    const ctx = this.get();
    return {
      requestId: ctx.requestId,
      userId: ctx.userId,
      sessionId: ctx.sessionId,
      traceId: ctx.traceId,
      spanId: ctx.spanId
    };
  }
};
