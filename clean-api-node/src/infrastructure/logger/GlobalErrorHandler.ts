/**
 * GlobalErrorHandler.ts
 *
 * Global error handler for uncaught exceptions and unhandled promise rejections.
 *
 * Purpose:
 * - Catches errors that escape all try/catch blocks (last line of defense)
 * - Logs them with full context (stack, cause chain, memory usage)
 * - Triggers graceful shutdown (the process is in an undefined state)
 * - Prevents Node.js from silently swallowing promise rejections
 *
 * SOLID:
 * - Single Responsibility: only handles process-level errors
 *
 * References:
 * - https://nodejs.org/api/process.html#event-uncaughtexception
 * - https://nodejs.org/api/process.html#event-unhandledrejection
 *
 * Best Practices:
 * - uncaughtException: process is in undefined state, MUST exit
 * - unhandledRejection: log and continue (but fix the underlying bug!)
 */

import type { ILogger } from '../../application/ports/ILogger.js';
import { serializeError } from './ErrorSerializer.js';

export interface GlobalErrorHandlerOptions {
  /** Logger to use (defaults to app logger from LoggerFactory) */
  logger?: ILogger;

  /** Callback to invoke for graceful shutdown */
  onShutdown?: (reason: string) => Promise<void> | void;

  /** Whether to exit the process after an uncaughtException (default: true) */
  exitOnUncaught?: boolean;

  /** Exit code to use (default: 1) */
  exitCode?: number;
}

export class GlobalErrorHandler {
  private readonly logger: ILogger;
  private readonly onShutdown?: (reason: string) => Promise<void> | void;
  private readonly exitOnUncaught: boolean;
  private readonly exitCode: number;
  private registered = false;

  constructor(options: GlobalErrorHandlerOptions = {}) {
    this.logger = options.logger ?? this.createDefaultLogger();
    this.onShutdown = options.onShutdown;
    this.exitOnUncaught = options.exitOnUncaught ?? true;
    this.exitCode = options.exitCode ?? 1;
  }

  /**
   * Register the global error handlers.
   * Safe to call multiple times — only registers once.
   */
  register(): void {
    if (this.registered) {
      return;
    }
    this.registered = true;

    process.on('uncaughtException', this.handleUncaughtException);
    process.on('unhandledRejection', this.handleUnhandledRejection);
    process.on('warning', this.handleWarning);

    this.logger.info('Global error handler registered', {
      category: 'system',
      exitOnUncaught: this.exitOnUncaught
    });
  }

  /**
   * Unregister the global error handlers.
   * Mainly useful for tests.
   */
  unregister(): void {
    if (!this.registered) {
      return;
    }
    this.registered = false;

    process.removeListener('uncaughtException', this.handleUncaughtException);
    process.removeListener('unhandledRejection', this.handleUnhandledRejection);
    process.removeListener('warning', this.handleWarning);
  }

  // ============================================
  // Handlers
  // ============================================

  private handleUncaughtException = (error: Error): void => {
    this.logger.fatal('Uncaught exception', {
      category: 'system',
      error,
      memoryUsage: this.getMemoryUsage(),
      exitOnUncaught: this.exitOnUncaught
    });

    if (this.exitOnUncaught) {
      this.shutdown('uncaughtException');
    }
  };

  private handleUnhandledRejection = (reason: unknown): void => {
    this.logger.error('Unhandled promise rejection', {
      category: 'system',
      error: reason instanceof Error ? reason : new Error(String(reason)),
      memoryUsage: this.getMemoryUsage()
    });

    // Note: We don't exit here, but the bug MUST be fixed.
    // In a future Node.js version, unhandled rejections will crash the process.
  };

  private handleWarning = (warning: Error): void => {
    this.logger.warn('Node.js process warning', {
      category: 'system',
      warning: serializeError(warning)
    });
  };

  // ============================================
  // Helpers
  // ============================================

  private async shutdown(reason: string): Promise<void> {
    this.logger.info('Initiating graceful shutdown', { category: 'system', reason });

    // Give the logger time to flush
    await new Promise((resolve) => setTimeout(resolve, 100));

    if (this.onShutdown) {
      try {
        await this.onShutdown(reason);
      } catch (shutdownError) {
        this.logger.fatal('Error during graceful shutdown', {
          category: 'system',
          error: shutdownError instanceof Error ? shutdownError : new Error(String(shutdownError))
        });
      }
    }

    process.exit(this.exitCode);
  }

  private getMemoryUsage(): Record<string, number> {
    const mem = process.memoryUsage();
    return {
      rssMb: Math.round(mem.rss / 1024 / 1024),
      heapUsedMb: Math.round(mem.heapUsed / 1024 / 1024),
      heapTotalMb: Math.round(mem.heapTotal / 1024 / 1024),
      externalMb: Math.round(mem.external / 1024 / 1024)
    };
  }

  private createDefaultLogger(): ILogger {
    // Lazy-load to avoid circular dependency during early bootstrap
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { LoggerFactory } = require('./LoggerFactory.js');
    return LoggerFactory.app();
  }
}
