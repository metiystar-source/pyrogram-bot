/**
 * Environment config unit tests.
 *
 * Verifies that env vars are parsed correctly and invalid configs fail fast.
 * Also verifies production-specific security rules.
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest';

describe('Environment config', () => {
  const originalEnv = { ...process.env };

  beforeEach(() => {
    process.env = { ...originalEnv };
    // Set required vars with valid production-like values
    process.env['NODE_ENV'] = 'development';
    process.env['DATABASE_URL'] = 'postgresql://user:pass@localhost:5432/db';
    process.env['JWT_ACCESS_SECRET'] = 'a'.repeat(32);
    process.env['JWT_REFRESH_SECRET'] = 'b'.repeat(32);
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  describe('default values', () => {
    it('should load with defaults when required vars are set', async () => {
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      const env = loadEnvironment();
      expect(env.NODE_ENV).toBe('development');
      expect(env.PORT).toBe(3000);
      expect(env.BCRYPT_SALT_ROUNDS).toBe(12);
      expect(env.JWT_ACCESS_EXPIRES_IN).toBe('15m');
      expect(env.JWT_REFRESH_EXPIRES_IN).toBe('7d');
      expect(env.HELMET_ENABLED).toBe(true);
      expect(env.COMPRESSION_ENABLED).toBe(true);
    });

    it('should parse CORS_ORIGINS into an array', async () => {
      process.env['CORS_ORIGINS'] = 'http://a.com,http://b.com';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      const env = loadEnvironment();
      expect(env.CORS_ORIGINS).toEqual(['http://a.com', 'http://b.com']);
    });

    it('should coerce numeric env vars to numbers', async () => {
      process.env['PORT'] = '8080';
      process.env['BCRYPT_SALT_ROUNDS'] = '10';
      process.env['DATABASE_POOL_MAX'] = '20';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      const env = loadEnvironment();
      expect(env.PORT).toBe(8080);
      expect(env.BCRYPT_SALT_ROUNDS).toBe(10);
      expect(env.DATABASE_POOL_MAX).toBe(20);
    });

    it('should parse boolean env vars correctly', async () => {
      process.env['DATABASE_LOGGING'] = 'true';
      process.env['HELMET_ENABLED'] = 'false';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      const env = loadEnvironment();
      expect(env.DATABASE_LOGGING).toBe(true);
      expect(env.HELMET_ENABLED).toBe(false);
    });
  });

  describe('validation failures', () => {
    it('should fail when DATABASE_URL is missing', async () => {
      delete process.env['DATABASE_URL'];
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow();
    });

    it('should fail when DATABASE_URL is not a valid URL', async () => {
      process.env['DATABASE_URL'] = 'not-a-url';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow();
    });

    it('should fail when JWT secrets are too short', async () => {
      process.env['JWT_ACCESS_SECRET'] = 'short';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow();
    });

    it('should fail when JWT duration format is invalid', async () => {
      process.env['JWT_ACCESS_EXPIRES_IN'] = '15minutes';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow();
    });

    it('should fail when BCRYPT_SALT_ROUNDS is out of range', async () => {
      process.env['BCRYPT_SALT_ROUNDS'] = '5';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow();
    });

    it('should fail when NODE_ENV is invalid', async () => {
      process.env['NODE_ENV'] = 'staging';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow();
    });
  });

  describe('production-specific rules', () => {
    beforeEach(() => {
      process.env['NODE_ENV'] = 'production';
      process.env['JWT_ACCESS_SECRET'] = 'a'.repeat(32);
      process.env['JWT_REFRESH_SECRET'] = 'b'.repeat(32);
      process.env['CORS_ORIGINS'] = 'https://app.example.com';
      process.env['LOG_LEVEL'] = 'info';
      process.env['COOKIE_SECURE'] = 'true';
    });

    it('should pass with all production-safe values', async () => {
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      const env = loadEnvironment();
      expect(env.NODE_ENV).toBe('production');
    });

    it('should fail when CORS_ORIGINS is "*" in production', async () => {
      process.env['CORS_ORIGINS'] = '*';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow(/CORS_ORIGINS/);
    });

    it('should fail when LOG_LEVEL is debug in production', async () => {
      process.env['LOG_LEVEL'] = 'debug';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow(/LOG_LEVEL/);
    });

    it('should fail when JWT_ACCESS_SECRET equals JWT_REFRESH_SECRET in production', async () => {
      const secret = 'a'.repeat(32);
      process.env['JWT_ACCESS_SECRET'] = secret;
      process.env['JWT_REFRESH_SECRET'] = secret;
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow(/JWT_REFRESH_SECRET/);
    });

    it('should fail when COOKIE_SECURE is false in production', async () => {
      process.env['COOKIE_SECURE'] = 'false';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow(/COOKIE_SECURE/);
    });

    it('should fail when DATABASE_LOGGING is true in production', async () => {
      process.env['DATABASE_LOGGING'] = 'true';
      const { loadEnvironment, resetEnvironmentCache } = await import(
        '../../../src/infrastructure/config/environment.js'
      );
      resetEnvironmentCache();
      expect(() => loadEnvironment()).toThrow(/DATABASE_LOGGING/);
    });
  });
});
