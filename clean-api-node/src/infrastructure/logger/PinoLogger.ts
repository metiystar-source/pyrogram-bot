/**
 * PinoLogger.ts
 *
 * Implementation of ILogger using Pino.
 *
 * Purpose:
 * - High-performance structured JSON logging
 * - Pretty-printing in development, JSON in production
 * - Supports child loggers with contextual bindings
 * - Automatically enriches entries with context from LogContext
 * - Serializes errors with stack traces and cause chains
 *
 * SOLID:
 * - Dependency Inversion: implements the application port ILogger
 * - Single Responsibility: only logs
 */

import pino, { Logger as PinoLoggerInstance, Bindings } from 'pino';
import type { ILogger, LogCategory, LogMetadata } from '../../application/ports/ILogger.js';
import { getConfig } from '../config/config.js';
import { logContext } from './LogContext.js';
import { serializeError } from './ErrorSerializer.js';

export class PinoLogger implements ILogger {
  private readonly logger: PinoLoggerInstance;
  private readonly category: LogCategory | undefined;

  constructor(category?: LogCategory) {
    const config = getConfig();
    this.category = category;
    this.logger = pino({
      level: config.logging.level,
      transport: config.app.isDevelopment
        ? {
            target: 'pino-pretty',
            options: {
              colorize: true,
              translateTime: 'SYS:standard',
              ignore: 'pid,hostname'
            }
          }
        : undefined,
      redact: config.logging.redactEnabled
        ? {
            paths: [...config.logging.redactPaths],
            censor: '[REDACTED]'
          }
        : undefined,
      base: {
        service: config.app.name,
        version: config.app.version,
        env: config.app.env,
        ...(category ? { category } : {})
      },
      // Custom serializers for better error logging
      serializers: {
        error: (value: unknown) => {
          if (value instanceof Error) {
            return serializeError(value);
          }
          return value;
        }
      }
    });
  }

  /**
   * Private constructor for creating child loggers from an existing Pino instance.
   */
  private static fromPinoInstance(
    instance: PinoLoggerInstance,
    category?: LogCategory
  ): PinoLogger {
    const logger = Object.create(PinoLogger.prototype);
    logger.logger = instance;
    logger.category = category;
    return logger;
  }

  trace(msg: string, meta?: LogMetadata): void {
    this.logger.trace(this.enrichMeta(meta), msg);
  }

  debug(msg: string, meta?: LogMetadata): void {
    this.logger.debug(this.enrichMeta(meta), msg);
  }

  info(msg: string, meta?: LogMetadata): void {
    this.logger.info(this.enrichMeta(meta), msg);
  }

  warn(msg: string, meta?: LogMetadata): void {
    this.logger.warn(this.enrichMeta(meta), msg);
  }

  error(msg: string, meta?: LogMetadata): void {
    this.logger.error(this.enrichMeta(meta), msg);
  }

  fatal(msg: string, meta?: LogMetadata): void {
    this.logger.fatal(this.enrichMeta(meta), msg);
  }

  child(bindings: LogMetadata): ILogger {
    const childLogger = this.logger.child(this.toBindings(bindings));
    return PinoLogger.fromPinoInstance(childLogger, this.category);
  }

  forCategory(category: LogCategory): ILogger {
    // If already has a category, create a child that overrides it
    const childLogger = this.logger.child({ category } as Bindings);
    return PinoLogger.fromPinoInstance(childLogger, category);
  }

  /**
   * Enrich log metadata with context from AsyncLocalStorage.
   * This is what makes the logger "context-aware" — every log
   * automatically includes the current requestId, userId, etc.
   * without the caller having to pass them.
   */
  private enrichMeta(meta?: LogMetadata): Record<string, unknown> {
    const ctx = logContext.get();
    const enriched: Record<string, unknown> = { ...meta };

    // Inject context fields (if not already provided by the caller)
    if (!enriched.requestId && ctx.requestId) {
      enriched.requestId = ctx.requestId;
    }
    if (!enriched.userId && ctx.userId) {
      enriched.userId = ctx.userId;
    }
    if (!enriched.sessionId && ctx.sessionId) {
      enriched.sessionId = ctx.sessionId;
    }
    if (!enriched.traceId && ctx.traceId) {
      enriched.traceId = ctx.traceId;
    }

    // Serialize Error objects (if any)
    if (enriched.error instanceof Error) {
      enriched.error = serializeError(enriched.error);
    } else if (
      enriched.error &&
      typeof enriched.error === 'object' &&
      'message' in enriched.error
    ) {
      enriched.error = serializeError(enriched.error);
    }

    return enriched;
  }

  /**
   * Convert LogMetadata to Pino Bindings (only context fields, not log-level data).
   */
  private toBindings(meta: LogMetadata): Bindings {
    const bindings: Bindings = {};
    if (meta.category) bindings.category = meta.category;
    if (meta.requestId) bindings.requestId = meta.requestId;
    if (meta.userId) bindings.userId = meta.userId;
    if (meta.sessionId) bindings.sessionId = meta.sessionId;
    if (meta.operation) bindings.operation = meta.operation;
    return bindings;
  }
}
