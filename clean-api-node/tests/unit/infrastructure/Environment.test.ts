/**
 * Environment config unit tests.
 *
 * Verifies that env vars are parsed correctly and invalid configs fail fast.
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest';

describe('Environment config', () => {
  const originalEnv = { ...process.env };

  beforeEach(() => {
    process.env = { ...originalEnv };
    // Set required vars
    process.env['NODE_ENV'] = 'development';
    process.env['DATABASE_URL'] = 'postgresql://user:pass@localhost:5432/db';
    process.env['JWT_ACCESS_SECRET'] = 'a'.repeat(32);
    process.env['JWT_REFRESH_SECRET'] = 'b'.repeat(32);
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  it('should load with defaults when required vars are set', async () => {
    const { loadEnvironment, resetEnvironmentCache } = await import(
      '../../../src/infrastructure/config/environment.js'
    );
    resetEnvironmentCache();
    const env = loadEnvironment();
    expect(env.NODE_ENV).toBe('development');
    expect(env.PORT).toBe(3000);
    expect(env.BCRYPT_SALT_ROUNDS).toBe(12);
  });

  it('should fail when DATABASE_URL is missing', async () => {
    delete process.env['DATABASE_URL'];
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
});
