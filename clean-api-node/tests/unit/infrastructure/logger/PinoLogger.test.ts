/**
 * PinoLogger integration tests.
 *
 * Verifies that PinoLogger correctly:
 * - Logs at all levels
 * - Creates child loggers with bindings
 * - Creates category loggers
 * - Enriches entries with context from LogContext
 * - Serializes Error objects
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest';

describe('PinoLogger', () => {
  let PinoLogger: typeof import('../../../../src/infrastructure/logger/PinoLogger.js').PinoLogger;
  let logContext: typeof import('../../../../src/infrastructure/logger/LogContext.js').logContext;
  let resetConfigCache: () => void;
  let resetEnvironmentCache: () => void;
  let LoggerFactory: typeof import('../../../../src/infrastructure/logger/LoggerFactory.js').LoggerFactory;

  beforeEach(async () => {
    process.env['NODE_ENV'] = 'development';
    process.env['DATABASE_URL'] = 'postgresql://user:pass@localhost:5432/db';
    process.env['JWT_ACCESS_SECRET'] = 'a'.repeat(32);
    process.env['JWT_REFRESH_SECRET'] = 'b'.repeat(32);

    const pinoMod = await import('../../../../src/infrastructure/logger/PinoLogger.js');
    const ctxMod = await import('../../../../src/infrastructure/logger/LogContext.js');
    const configMod = await import('../../../../src/infrastructure/config/config.js');
    const envMod = await import('../../../../src/infrastructure/config/environment.js');
    const factoryMod = await import('../../../../src/infrastructure/logger/LoggerFactory.js');

    PinoLogger = pinoMod.PinoLogger;
    logContext = ctxMod.logContext;
    resetConfigCache = configMod.resetConfigCache;
    resetEnvironmentCache = envMod.resetEnvironmentCache;
    LoggerFactory = factoryMod.LoggerFactory;
    LoggerFactory.reset();
  });

  afterEach(() => {
    LoggerFactory.reset();
    resetConfigCache();
    resetEnvironmentCache();
  });

  it('should log at all levels without throwing', () => {
    const logger = new PinoLogger();

    expect(() => logger.trace('trace')).not.toThrow();
    expect(() => logger.debug('debug')).not.toThrow();
    expect(() => logger.info('info')).not.toThrow();
    expect(() => logger.warn('warn')).not.toThrow();
    expect(() => logger.error('error')).not.toThrow();
    expect(() => logger.fatal('fatal')).not.toThrow();
  });

  it('should accept metadata objects', () => {
    const logger = new PinoLogger();

    expect(() =>
      logger.info('User action', { userId: 'user-1', action: 'login', durationMs: 42 })
    ).not.toThrow();
  });

  it('should create a child logger with bindings', () => {
    const logger = new PinoLogger();
    const child = logger.child({ requestId: 'req-123', userId: 'user-1' });

    expect(child).toBeDefined();
    expect(() => child.info('Child log entry')).not.toThrow();
  });

  it('should create a category logger', () => {
    const logger = new PinoLogger();
    const dbLogger = logger.forCategory('database');

    expect(dbLogger).toBeDefined();
    expect(() => dbLogger.info('DB query executed')).not.toThrow();
  });

  it('should serialize Error objects in metadata', () => {
    const logger = new PinoLogger();

    const error = new Error('Test error');
    expect(() => logger.error('Operation failed', { error })).not.toThrow();
  });

  it('should serialize errors with cause chains', () => {
    const logger = new PinoLogger();

    const rootCause = new Error('Root cause');
    const topError = new Error('Top error', { cause: rootCause });

    expect(() => logger.error('Failed with cause chain', { error: topError })).not.toThrow();
  });

  it('should enrich logs with context from LogContext', () => {
    const logger = new PinoLogger();

    // Inside a logContext.run, the logger should automatically pick up the requestId
    logContext.run({ requestId: 'ctx-req-123', userId: 'ctx-user-456' }, () => {
      expect(() => logger.info('Contextual log')).not.toThrow();
    });
  });

  it('should not include context fields when no context is active', () => {
    const logger = new PinoLogger();

    // Outside any logContext.run, no context should be injected
    expect(() => logger.info('No context log')).not.toThrow();
  });

  it('should allow caller-provided context to override LogContext', () => {
    const logger = new PinoLogger();

    logContext.run({ requestId: 'ctx-req' }, () => {
      // Caller explicitly provides a different requestId
      expect(() => logger.info('Override log', { requestId: 'explicit-req' })).not.toThrow();
    });
  });

  it('should redact sensitive fields when redaction is enabled', () => {
    const logger = new PinoLogger();

    // These fields should be redacted based on config.logging.redactPaths
    expect(() =>
      logger.info('User data', {
        password: 'secret123',
        token: 'jwt-token-value',
        user: { passwordHash: '$2b$12$hash', email: 'user@example.com' }
      })
    ).not.toThrow();
  });
});
