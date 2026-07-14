/**
 * environment.ts
 *
 * Loads and validates ALL environment variables using Zod.
 *
 * Design Goals:
 * 1. Fail-fast: app crashes at startup if any required var is missing/invalid
 * 2. Typed: every var has a strict TypeScript type (no `string | undefined`)
 * 3. Normalized: e.g. CORS_ORIGINS string → string[] array
 * 4. Secure: secrets validated for minimum length, production-specific rules
 * 5. Self-documenting: each field has a description visible in the schema
 *
 * Production Readiness:
 * - In production mode, defaults are NOT allowed for security-critical vars
 * - Secrets must come from env vars (never from code)
 * - All values are validated against business rules (ranges, formats)
 * - No hardcoded values anywhere else in the codebase
 *
 * SOLID:
 * - Single Responsibility: only parses environment variables
 * - Open/Closed: new env vars can be added by extending the schema
 */

import { z } from 'zod';

// ============================================
// Reusable schema fragments
// ============================================

const positiveInt = z.coerce.number().int().positive();

const durationString = z
  .string()
  .regex(/^\d+(s|m|h|d|w)$/, 'Duration must be in format like "15m", "7d", "1h", "30s", "2w"');

const url = z.string().url();

const secret = z
  .string()
  .min(32, 'Secret must be at least 32 characters long (use `openssl rand -hex 32`)');

/**
 * Boolean schema that correctly parses "true"/"false" strings from env vars.
 * Note: z.coerce.boolean() is incorrect for env vars because it treats any
 * non-empty string (including "false") as true.
 */
const booleanEnv = z
  .string()
  .or(z.boolean())
  .transform((v) => {
    if (typeof v === 'boolean') {
      return v;
    }
    const lower = v.toLowerCase().trim();
    if (lower === 'true' || lower === '1' || lower === 'yes') {
      return true;
    }
    if (lower === 'false' || lower === '0' || lower === 'no' || lower === '') {
      return false;
    }
    throw new Error(`Expected boolean, received string "${v}"`);
  })
  .default('false');

// ============================================
// Environment schema
// ============================================

const EnvironmentSchema = z
  .object({
    // ----------------------------------------
    // Application
    // ----------------------------------------
    NODE_ENV: z
      .enum(['development', 'production', 'test'])
      .default('development')
      .describe('Runtime environment. Affects logging, error messages, and security defaults.'),

    PORT: positiveInt.default(3000).describe('HTTP server port.'),

    HOST: z.string().default('0.0.0.0').describe('HTTP server bind address.'),

    APP_NAME: z.string().default('clean-api-node').describe('Application name (for logging/metrics).'),

    APP_VERSION: z
      .string()
      .default('1.0.0')
      .describe('Application version (semver). Injected at build time.'),

    // ----------------------------------------
    // Database
    // ----------------------------------------
    DATABASE_URL: url.describe(
      'PostgreSQL connection URL. Example: postgresql://user:pass@host:5432/db?schema=public'
    ),

    DATABASE_POOL_MAX: positiveInt
      .default(10)
      .describe('Maximum number of connections in the Prisma pool.'),

    DATABASE_POOL_TIMEOUT_MS: positiveInt
      .default(30000)
      .describe('Connection acquisition timeout in milliseconds.'),

    DATABASE_LOGGING: booleanEnv
      .default(false)
      .describe('Enable Prisma query logging (dev only).'),

    // ----------------------------------------
    // JWT Authentication
    // ----------------------------------------
    JWT_ACCESS_SECRET: secret.describe('Secret for signing access tokens. Use 32+ random hex chars.'),

    JWT_REFRESH_SECRET: secret.describe(
      'Secret for signing refresh tokens. Must differ from JWT_ACCESS_SECRET.'
    ),

    JWT_ACCESS_EXPIRES_IN: durationString
      .default('15m')
      .describe('Access token lifetime. Format: <number><s|m|h|d|w>, e.g. "15m", "1h".'),

    JWT_REFRESH_EXPIRES_IN: durationString
      .default('7d')
      .describe('Refresh token lifetime. Format: <number><s|m|h|d|w>, e.g. "7d", "30d".'),

    JWT_ISSUER: z
      .string()
      .default('clean-api-node')
      .describe('JWT `iss` claim. Identifies the token issuer.'),

    JWT_AUDIENCE: z
      .string()
      .default('clean-api-node-client')
      .describe('JWT `aud` claim. Identifies the intended recipient.'),

    // ----------------------------------------
    // Password Hashing
    // ----------------------------------------
    BCRYPT_SALT_ROUNDS: z.coerce
      .number()
      .int()
      .min(8, 'BCRYPT_SALT_ROUNDS must be at least 8')
      .max(15, 'BCRYPT_SALT_ROUNDS must not exceed 15 (performance)')
      .default(12)
      .describe('bcrypt cost factor. 10-12 recommended; higher = slower but safer.'),

    // ----------------------------------------
    // Rate Limiting
    // ----------------------------------------
    RATE_LIMIT_WINDOW_MS: positiveInt
      .default(900000) // 15 minutes
      .describe('Rate-limit window in milliseconds.'),

    RATE_LIMIT_MAX: positiveInt
      .default(100)
      .describe('Max requests per window for general endpoints.'),

    AUTH_RATE_LIMIT_MAX: positiveInt
      .default(5)
      .describe('Max requests per window for /auth/login and /auth/register.'),

    RATE_LIMIT_TRUST_PROXY: booleanEnv
      .default(true)
      .describe('Trust X-Forwarded-For header (set false if running without a reverse proxy).'),

    // ----------------------------------------
    // CORS
    // ----------------------------------------
    CORS_ORIGINS: z
      .string()
      .default('http://localhost:3000,http://localhost:3001')
      .transform((s) => s.split(',').map((o) => o.trim()).filter((o) => o.length > 0))
      .describe('Comma-separated allowed CORS origins. Use "*" to allow all (NOT recommended in prod).'),

    CORS_CREDENTIALS: booleanEnv
      .default(true)
      .describe('Allow cookies and Authorization headers in CORS requests.'),

    // ----------------------------------------
    // Logging
    // ----------------------------------------
    LOG_LEVEL: z
      .enum(['fatal', 'error', 'warn', 'info', 'debug', 'trace'])
      .default('info')
      .describe('Minimum log level. Use "debug" in dev, "info" or "warn" in prod.'),

    LOG_REDACT_ENABLED: booleanEnv
      .default(true)
      .describe('Redact sensitive fields (password, token, secret) from logs.'),

    // ----------------------------------------
    // HTTP Server (Express)
    // ----------------------------------------
    BODY_LIMIT_JSON: z
      .string()
      .default('1mb')
      .describe('Maximum JSON request body size. Examples: "100kb", "1mb", "10mb".'),

    BODY_LIMIT_URLENCODED: z
      .string()
      .default('1mb')
      .describe('Maximum URL-encoded request body size.'),

    TRUST_PROXY_HOPS: positiveInt
      .default(1)
      .describe('Number of trusted reverse-proxy hops (for X-Forwarded-* headers).'),

    REQUEST_TIMEOUT_MS: positiveInt
      .default(30000)
      .describe('In-flight request timeout in milliseconds.'),

    // ----------------------------------------
    // Graceful Shutdown
    // ----------------------------------------
    SHUTDOWN_TIMEOUT_MS: positiveInt
      .default(30000)
      .describe('Maximum time to wait for in-flight requests during shutdown, in milliseconds.'),

    // ----------------------------------------
    // HTTP Client (outbound)
    // ----------------------------------------
    HTTP_CLIENT_TIMEOUT_MS: positiveInt
      .default(10000)
      .describe('Outbound HTTP client default timeout in milliseconds.'),

    HTTP_CLIENT_MAX_RETRIES: z.coerce
      .number()
      .int()
      .min(0)
      .max(5)
      .default(3)
      .describe('Maximum retry attempts for failed outbound HTTP requests.'),

    // ----------------------------------------
    // Health Check
    // ----------------------------------------
    HEALTH_CHECK_PATH: z
      .string()
      .default('/health')
      .describe('Path for the shallow health check endpoint.'),

    READINESS_CHECK_PATH: z
      .string()
      .default('/ready')
      .describe('Path for the deep readiness check endpoint.'),

    // ----------------------------------------
    // Security
    // ----------------------------------------
    COOKIE_SECURE: booleanEnv
      .default(false)
      .describe('Set Secure flag on cookies (set to true in production behind HTTPS).'),

    COOKIE_HTTP_ONLY: booleanEnv
      .default(true)
      .describe('Set HttpOnly flag on cookies (recommended: true).'),

    COOKIE_SAME_SITE: z
      .enum(['strict', 'lax', 'none'])
      .default('lax')
      .describe('SameSite attribute for cookies.'),

    // ----------------------------------------
    // Helmet (security headers)
    // ----------------------------------------
    HELMET_ENABLED: booleanEnv
      .default(true)
      .describe('Enable Helmet security headers.'),

    // ----------------------------------------
    // Compression
    // ----------------------------------------
    COMPRESSION_ENABLED: booleanEnv
      .default(true)
      .describe('Enable gzip/deflate response compression.'),

    COMPRESSION_THRESHOLD: positiveInt
      .default(1024)
      .describe('Minimum response size in bytes to compress.')
  })
  .superRefine((env, ctx) => {
    // Production-only validations
    if (env.NODE_ENV === 'production') {
      // CORS_ORIGINS must NOT contain "*" in production
      if (env.CORS_ORIGINS.includes('*')) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['CORS_ORIGINS'],
          message: 'CORS_ORIGINS must not be "*" in production. Specify explicit origins.'
        });
      }

      // LOG_LEVEL must not be "debug" or "trace" in production
      if (env.LOG_LEVEL === 'debug' || env.LOG_LEVEL === 'trace') {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['LOG_LEVEL'],
          message: 'LOG_LEVEL must not be "debug" or "trace" in production.'
        });
      }

      // Access and refresh secrets must differ
      if (env.JWT_ACCESS_SECRET === env.JWT_REFRESH_SECRET) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['JWT_REFRESH_SECRET'],
          message: 'JWT_REFRESH_SECRET must differ from JWT_ACCESS_SECRET.'
        });
      }

      // Cookie secure must be true in production
      if (!env.COOKIE_SECURE) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['COOKIE_SECURE'],
          message: 'COOKIE_SECURE must be true in production (behind HTTPS).'
        });
      }

      // DATABASE_LOGGING should be false in production
      if (env.DATABASE_LOGGING) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['DATABASE_LOGGING'],
          message: 'DATABASE_LOGGING should be false in production.'
        });
      }
    }
  });

export type Environment = z.infer<typeof EnvironmentSchema>;

// ============================================
// Cache + lifecycle
// ============================================

let cachedEnv: Environment | null = null;

/**
 * Parse and validate environment variables.
 * Throws a descriptive error if any var is missing or invalid.
 *
 * @throws Error if validation fails
 */
export function loadEnvironment(): Environment {
  const parsed = EnvironmentSchema.safeParse(process.env);

  if (!parsed.success) {
    const errors = parsed.error.issues
      .map((issue) => {
        const path = issue.path.join('.') || '(root)';
        return `  - ${path}: ${issue.message}`;
      })
      .join('\n');
    throw new Error(
      `❌ Invalid environment configuration:\n${errors}\n\n` +
        `Check your .env file against .env.example.`
    );
  }

  cachedEnv = parsed.data;
  return cachedEnv;
}

/**
 * Get the cached environment. Loads it on first call.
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
