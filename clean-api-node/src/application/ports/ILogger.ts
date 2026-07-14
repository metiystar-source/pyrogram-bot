/**
 * ILogger.ts
 *
 * Application port for structured, categorized logging.
 *
 * Purpose:
 * - Provides a consistent logging interface across all layers
 * - Decouples use cases from the logger implementation (Pino, Winston, etc.)
 * - Supports child loggers with contextual bindings (requestId, userId, etc.)
 * - Supports log categories for filtering and routing
 * - Supports structured error logging with stack traces and cause chains
 *
 * SOLID:
 * - Dependency Inversion: application defines, infrastructure implements
 * - Interface Segregation: separate methods for different log concerns
 *
 * Log Levels (in order of severity):
 *   trace → debug → info → warn → error → fatal
 *
 * Log Categories:
 *   - 'app'        : General application lifecycle (startup, shutdown)
 *   - 'http'       : HTTP request/response logging
 *   - 'database'   : Database operations
 *   - 'auth'       : Authentication and authorization
 *   - 'business'   : Business logic events
 *   - 'security'   : Security-related events (audit)
 *   - 'performance': Performance metrics
 *   - 'system'     : System-level events (memory, CPU)
 */

// ============================================
// Log Categories
// ============================================

export type LogCategory =
  | 'app'
  | 'http'
  | 'database'
  | 'auth'
  | 'business'
  | 'security'
  | 'performance'
  | 'system';

// ============================================
// Log Entry shape (for structured logging)
// ============================================

/**
 * Structured metadata that accompanies every log entry.
 * All fields are optional; only provide what's relevant.
 */
export interface LogMetadata {
  /** Category for filtering and routing */
  category?: LogCategory;

  /** Correlation/request ID for tracing a request across services */
  requestId?: string;

  /** User ID (when authenticated) */
  userId?: string;

  /** Session ID */
  sessionId?: string;

  /** Operation name (e.g. "RegisterUserUseCase.execute") */
  operation?: string;

  /** Duration in milliseconds (for performance logs) */
  durationMs?: number;

  /** Error object (will be serialized with stack and cause chain) */
  error?: Error | { message: string; stack?: string; cause?: unknown };

  /** Any additional structured data */
  [key: string]: unknown;
}

// ============================================
// Logger interface
// ============================================

export interface ILogger {
  /**
   * Log at TRACE level (very detailed, typically disabled in production).
   */
  trace(msg: string, meta?: LogMetadata): void;

  /**
   * Log at DEBUG level (useful for development debugging).
   */
  debug(msg: string, meta?: LogMetadata): void;

  /**
   * Log at INFO level (general application flow).
   */
  info(msg: string, meta?: LogMetadata): void;

  /**
   * Log at WARN level (something unexpected but recoverable).
   */
  warn(msg: string, meta?: LogMetadata): void;

  /**
   * Log at ERROR level (a failure occurred, but the app can continue).
   */
  error(msg: string, meta?: LogMetadata): void;

  /**
   * Log at FATAL level (unrecoverable, app will shut down).
   */
  fatal(msg: string, meta?: LogMetadata): void;

  /**
   * Create a child logger with additional contextual bindings.
   * The bindings are merged into every subsequent log entry.
   *
   * Example:
   *   const requestLogger = logger.child({ requestId: 'abc-123', userId: 'user-1' });
   *   requestLogger.info('Processing request'); // includes requestId and userId
   */
  child(bindings: LogMetadata): ILogger;

  /**
   * Create a child logger scoped to a specific category.
   * Useful for module-specific loggers.
   *
   * Example:
   *   const dbLogger = logger.forCategory('database');
   *   dbLogger.info('Query executed', { sql: 'SELECT * FROM users' });
   */
  forCategory(category: LogCategory): ILogger;
}
