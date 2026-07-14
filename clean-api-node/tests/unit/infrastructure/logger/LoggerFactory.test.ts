/**
 * LoggerFactory unit tests.
 *
 * Verifies that the factory creates and caches loggers correctly,
 * and that category loggers have the expected behavior.
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest';

describe('LoggerFactory', () => {
  let LoggerFactory: typeof import('../../../../src/infrastructure/logger/LoggerFactory.js').LoggerFactory;
  let resetConfigCache: () => void;
  let resetEnvironmentCache: () => void;

  beforeEach(async () => {
    process.env['NODE_ENV'] = 'development';
    process.env['DATABASE_URL'] = 'postgresql://user:pass@localhost:5432/db';
    process.env['JWT_ACCESS_SECRET'] = 'a'.repeat(32);
    process.env['JWT_REFRESH_SECRET'] = 'b'.repeat(32);

    const factoryMod = await import('../../../../src/infrastructure/logger/LoggerFactory.js');
    const configMod = await import('../../../../src/infrastructure/config/config.js');
    const envMod = await import('../../../../src/infrastructure/config/environment.js');

    LoggerFactory = factoryMod.LoggerFactory;
    resetConfigCache = configMod.resetConfigCache;
    resetEnvironmentCache = envMod.resetEnvironmentCache;
    LoggerFactory.reset();
  });

  afterEach(() => {
    LoggerFactory.reset();
    resetConfigCache();
    resetEnvironmentCache();
  });

  it('should return the same root logger instance', () => {
    const logger1 = LoggerFactory.getRootLogger();
    const logger2 = LoggerFactory.getRootLogger();
    expect(logger1).toBe(logger2);
  });

  it('should return the same category logger instance', () => {
    const logger1 = LoggerFactory.getCategoryLogger('database');
    const logger2 = LoggerFactory.getCategoryLogger('database');
    expect(logger1).toBe(logger2);
  });

  it('should return different loggers for different categories', () => {
    const dbLogger = LoggerFactory.database();
    const httpLogger = LoggerFactory.http();
    expect(dbLogger).not.toBe(httpLogger);
  });

  it('should provide all category convenience methods', () => {
    expect(LoggerFactory.app()).toBeDefined();
    expect(LoggerFactory.http()).toBeDefined();
    expect(LoggerFactory.database()).toBeDefined();
    expect(LoggerFactory.auth()).toBeDefined();
    expect(LoggerFactory.business()).toBeDefined();
    expect(LoggerFactory.security()).toBeDefined();
    expect(LoggerFactory.performance()).toBeDefined();
    expect(LoggerFactory.system()).toBeDefined();
  });

  it('should create a request-scoped logger with bindings', () => {
    const requestLogger = LoggerFactory.forRequest({ requestId: 'req-123' });
    expect(requestLogger).toBeDefined();
    expect(requestLogger).not.toBe(LoggerFactory.getRootLogger());
  });

  it('should reset all cached loggers', () => {
    const logger1 = LoggerFactory.getRootLogger();
    LoggerFactory.reset();
    const logger2 = LoggerFactory.getRootLogger();
    expect(logger1).not.toBe(logger2);
  });

  it('should support logging at all levels without throwing', () => {
    const logger = LoggerFactory.app();

    expect(() => logger.trace('trace message')).not.toThrow();
    expect(() => logger.debug('debug message')).not.toThrow();
    expect(() => logger.info('info message')).not.toThrow();
    expect(() => logger.warn('warn message')).not.toThrow();
    expect(() => logger.error('error message')).not.toThrow();
    expect(() => logger.fatal('fatal message')).not.toThrow();
  });

  it('should support child loggers with bindings', () => {
    const logger = LoggerFactory.app();
    const child = logger.child({ requestId: 'req-1', userId: 'user-1' });

    expect(child).toBeDefined();
    expect(() => child.info('child log')).not.toThrow();
  });

  it('should support creating a category logger from any logger', () => {
    const logger = LoggerFactory.getRootLogger();
    const dbLogger = logger.forCategory('database');

    expect(dbLogger).toBeDefined();
    expect(() => dbLogger.info('db log')).not.toThrow();
  });
});
