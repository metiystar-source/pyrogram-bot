/**
 * ILogger.ts
 *
 * Application port for structured logging.
 *
 * Purpose:
 * - Provides a consistent logging interface across all layers
 * - Decouples use cases from the logger implementation (Pino, Winston, etc.)
 * - Supports child loggers with contextual bindings
 *
 * SOLID:
 * - Dependency Inversion: application defines, infrastructure implements
 */

export interface ILogger {
  debug(msg: string, meta?: Record<string, unknown>): void;
  info(msg: string, meta?: Record<string, unknown>): void;
  warn(msg: string, meta?: Record<string, unknown>): void;
  error(msg: string, meta?: Record<string, unknown>): void;
  fatal(msg: string, meta?: Record<string, unknown>): void;

  /**
   * Create a child logger with additional contextual bindings.
   * Useful for adding requestId, userId, etc. to all log entries.
   */
  child(bindings: Record<string, unknown>): ILogger;
}
