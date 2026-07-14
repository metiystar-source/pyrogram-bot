/**
 * PinoLogger.ts
 *
 * Implementation of ILogger using Pino.
 *
 * Purpose:
 * - High-performance structured JSON logging
 * - Pretty-printing in development, JSON in production
 * - Supports child loggers for contextual bindings
 *
 * SOLID:
 * - Dependency Inversion: implements the application port ILogger
 * - Single Responsibility: only logs
 */

import pino, { Logger as PinoLoggerInstance } from 'pino';
import { ILogger } from '../../application/ports/ILogger.js';
import { getConfig } from '../config/config.js';

export class PinoLogger implements ILogger {
  private readonly logger: PinoLoggerInstance;

  constructor() {
    const config = getConfig();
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
        env: config.app.env
      }
    });
  }

  debug(msg: string, meta?: Record<string, unknown>): void {
    this.logger.debug(meta ?? {}, msg);
  }

  info(msg: string, meta?: Record<string, unknown>): void {
    this.logger.info(meta ?? {}, msg);
  }

  error(msg: string, meta?: Record<string, unknown>): void {
    this.logger.error(meta ?? {}, msg);
  }

  warn(msg: string, meta?: Record<string, unknown>): void {
    this.logger.warn(meta ?? {}, msg);
  }

  fatal(msg: string, meta?: Record<string, unknown>): void {
    this.logger.fatal(meta ?? {}, msg);
  }

  child(bindings: Record<string, unknown>): ILogger {
    return new PinoLoggerChild(this.logger.child(bindings));
  }
}

/**
 * Internal wrapper for child loggers.
 */
class PinoLoggerChild implements ILogger {
  constructor(private readonly logger: PinoLoggerInstance) {}

  debug(msg: string, meta?: Record<string, unknown>): void {
    this.logger.debug(meta ?? {}, msg);
  }

  info(msg: string, meta?: Record<string, unknown>): void {
    this.logger.info(meta ?? {}, msg);
  }

  error(msg: string, meta?: Record<string, unknown>): void {
    this.logger.error(meta ?? {}, msg);
  }

  warn(msg: string, meta?: Record<string, unknown>): void {
    this.logger.warn(meta ?? {}, msg);
  }

  fatal(msg: string, meta?: Record<string, unknown>): void {
    this.logger.fatal(meta ?? {}, msg);
  }

  child(bindings: Record<string, unknown>): ILogger {
    return new PinoLoggerChild(this.logger.child(bindings));
  }
}
