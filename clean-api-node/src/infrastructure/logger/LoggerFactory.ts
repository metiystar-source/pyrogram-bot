/**
 * LoggerFactory.ts
 *
 * Factory for creating categorized loggers.
 *
 * Purpose:
 * - Centralizes logger creation (single Pino instance shared by all)
 * - Provides pre-configured loggers for each category
 * - Automatically enriches log entries with context from LogContext
 *
 * SOLID:
 * - Single Responsibility: only creates loggers
 * - Open/Closed: new categories can be added without modifying this class
 */

import type { ILogger, LogCategory, LogMetadata } from '../../application/ports/ILogger.js';
import { PinoLogger } from './PinoLogger.js';

/**
 * Factory for creating and caching categorized loggers.
 * All loggers share the same underlying Pino instance.
 */
export class LoggerFactory {
  private static rootLogger: ILogger | null = null;
  private static readonly categoryLoggers = new Map<LogCategory, ILogger>();

  /**
   * Get the root logger (no category).
   * Creates it on first call.
   */
  static getRootLogger(): ILogger {
    if (!this.rootLogger) {
      this.rootLogger = new PinoLogger();
    }
    return this.rootLogger;
  }

  /**
   * Get a logger scoped to a specific category.
   * Cached — subsequent calls return the same instance.
   */
  static getCategoryLogger(category: LogCategory): ILogger {
    if (!this.categoryLoggers.has(category)) {
      const root = this.getRootLogger();
      this.categoryLoggers.set(category, root.forCategory(category));
    }
    return this.categoryLoggers.get(category)!;
  }

  /**
   * Convenience: get a logger for the 'app' category.
   */
  static app(): ILogger {
    return this.getCategoryLogger('app');
  }

  /**
   * Convenience: get a logger for the 'http' category.
   */
  static http(): ILogger {
    return this.getCategoryLogger('http');
  }

  /**
   * Convenience: get a logger for the 'database' category.
   */
  static database(): ILogger {
    return this.getCategoryLogger('database');
  }

  /**
   * Convenience: get a logger for the 'auth' category.
   */
  static auth(): ILogger {
    return this.getCategoryLogger('auth');
  }

  /**
   * Convenience: get a logger for the 'business' category.
   */
  static business(): ILogger {
    return this.getCategoryLogger('business');
  }

  /**
   * Convenience: get a logger for the 'security' category.
   */
  static security(): ILogger {
    return this.getCategoryLogger('security');
  }

  /**
   * Convenience: get a logger for the 'performance' category.
   */
  static performance(): ILogger {
    return this.getCategoryLogger('performance');
  }

  /**
   * Convenience: get a logger for the 'system' category.
   */
  static system(): ILogger {
    return this.getCategoryLogger('system');
  }

  /**
   * Create a request-scoped logger with bindings.
   * Typically called once per request with the requestId.
   */
  static forRequest(bindings: LogMetadata): ILogger {
    return this.getRootLogger().child(bindings);
  }

  /**
   * Reset all cached loggers. Useful for tests.
   */
  static reset(): void {
    this.rootLogger = null;
    this.categoryLoggers.clear();
  }
}
