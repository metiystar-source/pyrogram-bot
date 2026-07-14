/**
 * environment.ts
 *
 * Loads and validates all environment variables using Zod.
 *
 * Purpose:
 * - Fail-fast: app crashes at startup if required env vars are missing/invalid
 * - Typed config: no more `string | undefined` for env vars
 * - Single source of truth for env var parsing
 *
 * SOLID:
 * - Single Responsibility: only parses environment variables
 */

import { z } from 'zod';

const EnvironmentSchema = z.object({
  // Application
  NODE_ENV: z.enum(['development', 'production', 'test']).default('development'),
  PORT: z.coerce.number().int().positive().default(3000),
  HOST: z.string().default('0.0.0.0'),

  // Database
  DATABASE_URL: z.string().url(),

  // JWT
  JWT_ACCESS_SECRET: z.string().min(32, 'JWT_ACCESS_SECRET must be at least 32 characters'),
  JWT_REFRESH_SECRET: z.string().min(32, 'JWT_REFRESH_SECRET must be at least 32 characters'),
  JWT_ACCESS_EXPIRES_IN: z.string().default('15m'),
  JWT_REFRESH_EXPIRES_IN: z.string().default('7d'),

  // Password hashing
  BCRYPT_SALT_ROUNDS: z.coerce.number().int().min(8).max(15).default(12),

  // Rate limiting
  RATE_LIMIT_WINDOW_MS: z.coerce.number().int().positive().default(900000),
  RATE_LIMIT_MAX: z.coerce.number().int().positive().default(100),
  AUTH_RATE_LIMIT_MAX: z.coerce.number().int().positive().default(5),

  // CORS
  CORS_ORIGINS: z
    .string()
    .default('*')
    .transform((s) => s.split(',').map((o) => o.trim())),

  // Logging
  LOG_LEVEL: z
    .enum(['fatal', 'error', 'warn', 'info', 'debug', 'trace'])
    .default('info'),

  // Health check
  HEALTH_CHECK_PATH: z.string().default('/health')
});

export type Environment = z.infer<typeof EnvironmentSchema>;

let cachedEnv: Environment | null = null;

/**
 * Parse and validate environment variables.
 * Throws on first invalid/missing value.
 */
export function loadEnvironment(): Environment {
  const parsed = EnvironmentSchema.safeParse(process.env);

  if (!parsed.success) {
    const errors = parsed.error.issues
      .map((issue) => `  - ${issue.path.join('.')}: ${issue.message}`)
      .join('\n');
    throw new Error(`❌ Invalid environment configuration:\n${errors}`);
  }

  cachedEnv = parsed.data;
  return cachedEnv;
}

/**
 * Get the cached environment (must be loaded first).
 */
export function getEnvironment(): Environment {
  if (!cachedEnv) {
    return loadEnvironment();
  }
  return cachedEnv;
}

/**
 * Reset the cached environment. Useful for tests that modify process.env.
 */
export function resetEnvironmentCache(): void {
  cachedEnv = null;
}
