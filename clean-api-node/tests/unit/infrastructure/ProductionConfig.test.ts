/**
 * Test that simulates a production environment to verify the app starts.
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest';

describe('Production environment simulation', () => {
  const originalEnv = { ...process.env };

  beforeEach(() => {
    process.env = { ...originalEnv };
    // Production-safe configuration
    process.env['NODE_ENV'] = 'production';
    process.env['PORT'] = '3000';
    process.env['DATABASE_URL'] = 'postgresql://prod:secret@db.internal:5432/clean_api';
    process.env['JWT_ACCESS_SECRET'] = 'a'.repeat(64); // Different from refresh
    process.env['JWT_REFRESH_SECRET'] = 'b'.repeat(64);
    process.env['JWT_ACCESS_EXPIRES_IN'] = '15m';
    process.env['JWT_REFRESH_EXPIRES_IN'] = '7d';
    process.env['BCRYPT_SALT_ROUNDS'] = '12';
    process.env['CORS_ORIGINS'] = 'https://app.example.com,https://www.example.com';
    process.env['LOG_LEVEL'] = 'info';
    process.env['COOKIE_SECURE'] = 'true';
    process.env['DATABASE_LOGGING'] = 'false';
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  it('should load and validate a production-safe configuration', async () => {
    const { loadEnvironment, resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    const { getConfig, resetConfigCache, getConfigSnapshot } = await import(
      '../../../src/infrastructure/config/config.js'
    );

    resetEnvironmentCache();
    resetConfigCache();

    const env = loadEnvironment();
    expect(env.NODE_ENV).toBe('production');

    const config = getConfig();
    expect(config.app.isProduction).toBe(true);
    expect(config.cookie.secure).toBe(true);
    expect(config.cors.origins).toEqual([
      'https://app.example.com',
      'https://www.example.com'
    ]);

    const snapshot = getConfigSnapshot() as {
      jwt: { accessSecret: string; refreshSecret: string };
      database: { url: string };
    };
    // Secrets should be masked
    expect(snapshot.jwt.accessSecret).not.toBe(env.JWT_ACCESS_SECRET);
    expect(snapshot.jwt.accessSecret).toContain('...');
    // Database URL password should be masked
    expect(snapshot.database.url).toContain('***');
    expect(snapshot.database.url).not.toContain('secret');
  });

  it('should reject production config with wildcard CORS', async () => {
    process.env['CORS_ORIGINS'] = '*';
    const { loadEnvironment, resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    expect(() => loadEnvironment()).toThrow(/CORS_ORIGINS/);
  });

  it('should reject production config with identical JWT secrets', async () => {
    const sameSecret = 'x'.repeat(64);
    process.env['JWT_ACCESS_SECRET'] = sameSecret;
    process.env['JWT_REFRESH_SECRET'] = sameSecret;
    const { loadEnvironment, resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    expect(() => loadEnvironment()).toThrow(/JWT_REFRESH_SECRET/);
  });

  it('should reject production config with debug logging', async () => {
    process.env['LOG_LEVEL'] = 'debug';
    const { loadEnvironment, resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    expect(() => loadEnvironment()).toThrow(/LOG_LEVEL/);
  });

  it('should reject production config with insecure cookies', async () => {
    process.env['COOKIE_SECURE'] = 'false';
    const { loadEnvironment, resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    expect(() => loadEnvironment()).toThrow(/COOKIE_SECURE/);
  });

  it('should reject production config with database logging enabled', async () => {
    process.env['DATABASE_LOGGING'] = 'true';
    const { loadEnvironment, resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    expect(() => loadEnvironment()).toThrow(/DATABASE_LOGGING/);
  });
});
