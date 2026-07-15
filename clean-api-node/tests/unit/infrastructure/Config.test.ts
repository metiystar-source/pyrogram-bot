/**
 * AppConfig unit tests.
 *
 * Verifies that config.ts correctly derives values from environment,
 * including duration parsing and computed flags.
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest';

describe('AppConfig', () => {
  const originalEnv = { ...process.env };

  beforeEach(() => {
    process.env = { ...originalEnv };
    process.env['NODE_ENV'] = 'development';
    process.env['DATABASE_URL'] = 'postgresql://user:pass@localhost:5432/db';
    process.env['JWT_ACCESS_SECRET'] = 'a'.repeat(32);
    process.env['JWT_REFRESH_SECRET'] = 'b'.repeat(32);
    process.env['JWT_ACCESS_EXPIRES_IN'] = '15m';
    process.env['JWT_REFRESH_EXPIRES_IN'] = '7d';
    process.env['CORS_ORIGINS'] = 'http://localhost:3000,http://localhost:3001';
    process.env['APP_NAME'] = 'test-app';
    process.env['APP_VERSION'] = '2.0.0';
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  it('should derive isProduction/isDevelopment/isTest flags correctly', async () => {
    process.env['NODE_ENV'] = 'production';
    process.env['COOKIE_SECURE'] = 'true';
    process.env['CORS_ORIGINS'] = 'https://app.example.com';
    const { getConfig, resetConfigCache } = await import(
      '../../../src/infrastructure/config/config.js'
    );
    const { resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    resetConfigCache();
    const config = getConfig();
    expect(config.app.isProduction).toBe(true);
    expect(config.app.isDevelopment).toBe(false);
    expect(config.app.isTest).toBe(false);
  });

  it('should parse duration strings to seconds and milliseconds', async () => {
    process.env['JWT_ACCESS_EXPIRES_IN'] = '15m'; // 900s
    process.env['JWT_REFRESH_EXPIRES_IN'] = '7d'; // 604800s
    const { getConfig, resetConfigCache } = await import(
      '../../../src/infrastructure/config/config.js'
    );
    const { resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    resetConfigCache();
    const config = getConfig();
    expect(config.jwt.accessTtlSeconds).toBe(900);
    expect(config.jwt.accessTtlMs).toBe(900000);
    expect(config.jwt.refreshTtlSeconds).toBe(604800);
    expect(config.jwt.refreshTtlMs).toBe(604800000);
  });

  it('should support weeks (w) in duration parsing', async () => {
    process.env['JWT_REFRESH_EXPIRES_IN'] = '2w';
    const { getConfig, resetConfigCache } = await import(
      '../../../src/infrastructure/config/config.js'
    );
    const { resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    resetConfigCache();
    const config = getConfig();
    // 2 weeks = 14 days * 86400 = 1209600 seconds
    expect(config.jwt.refreshTtlSeconds).toBe(1209600);
  });

  it('should compute cors.allowAll correctly', async () => {
    process.env['CORS_ORIGINS'] = 'http://localhost:3000,http://localhost:3001';
    const { getConfig, resetConfigCache } = await import(
      '../../../src/infrastructure/config/config.js'
    );
    const { resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    resetConfigCache();
    const config = getConfig();
    expect(config.cors.allowAll).toBe(false);
    expect(config.cors.origins).toEqual(['http://localhost:3000', 'http://localhost:3001']);
  });

  it('should detect "*" in CORS origins', async () => {
    process.env['CORS_ORIGINS'] = '*';
    const { getConfig, resetConfigCache } = await import(
      '../../../src/infrastructure/config/config.js'
    );
    const { resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    resetConfigCache();
    const config = getConfig();
    expect(config.cors.allowAll).toBe(true);
  });

  it('should include redact paths for logger', async () => {
    const { getConfig, resetConfigCache } = await import(
      '../../../src/infrastructure/config/config.js'
    );
    const { resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    resetConfigCache();
    const config = getConfig();
    expect(config.logging.redactPaths).toContain('*.password');
    expect(config.logging.redactPaths).toContain('*.token');
    expect(config.logging.redactPaths).toContain('*.secret');
  });

  it('should be frozen (immutable)', async () => {
    const { getConfig, resetConfigCache } = await import(
      '../../../src/infrastructure/config/config.js'
    );
    const { resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    resetConfigCache();
    const config = getConfig();
    expect(Object.isFrozen(config)).toBe(true);
    expect(Object.isFrozen(config.app)).toBe(true);
    expect(Object.isFrozen(config.jwt)).toBe(true);
  });

  it('should return a snapshot with masked secrets', async () => {
    const { getConfigSnapshot, resetConfigCache } = await import(
      '../../../src/infrastructure/config/config.js'
    );
    const { resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    resetConfigCache();
    const snapshot = getConfigSnapshot() as {
      jwt: { accessSecret: string; refreshSecret: string };
      database: { url: string };
    };
    // Secrets should be masked (contain "...")
    expect(snapshot.jwt.accessSecret).toContain('...');
    expect(snapshot.jwt.refreshSecret).toContain('...');
    // Database URL should have masked password
    expect(snapshot.database.url).toContain('***');
    expect(snapshot.database.url).not.toContain('pass');
  });
});
