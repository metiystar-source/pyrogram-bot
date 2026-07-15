/**
 * config.ts
 *
 * Central application configuration object.
 *
 * Purpose:
 * - Aggregates all config values in ONE typed, immutable object
 * - Decouples other modules from direct env var access
 * - Provides derived values (TTLs in seconds/ms, parsed origins, feature flags)
 * - Single entry point: `getConfig()` is the ONLY way to read config anywhere
 *
 * Design Principles:
 * - All values come from environment.ts (which validates env vars)
 * - NO hardcoded values anywhere in this file
 * - NO `process.env` access anywhere outside environment.ts
 * - Frozen object graph: accidental mutation is impossible
 *
 * SOLID:
 * - Single Responsibility: holds and derives configuration
 * - Dependency Inversion: depends on environment.ts (the only process.env reader)
 */

import { getEnvironment, type Environment } from './environment.js';

// ============================================
// Types
// ============================================

export type AppEnv = 'development' | 'production' | 'test';

export interface AppConfig {
  readonly app: {
    readonly name: string;
    readonly version: string;
    readonly env: AppEnv;
    readonly port: number;
    readonly host: string;
    readonly isProduction: boolean;
    readonly isDevelopment: boolean;
    readonly isTest: boolean;
  };

  readonly database: {
    readonly url: string;
    readonly poolMax: number;
    readonly poolTimeoutMs: number;
    readonly logging: boolean;
  };

  readonly jwt: {
    readonly accessSecret: string;
    readonly refreshSecret: string;
    readonly accessExpiresIn: string;
    readonly refreshExpiresIn: string;
    readonly accessTtlSeconds: number;
    readonly accessTtlMs: number;
    readonly refreshTtlSeconds: number;
    readonly refreshTtlMs: number;
    readonly issuer: string;
    readonly audience: string;
  };

  readonly bcrypt: {
    readonly saltRounds: number;
  };

  readonly rateLimit: {
    readonly windowMs: number;
    readonly max: number;
    readonly authMax: number;
    readonly trustProxy: boolean;
  };

  readonly cors: {
    readonly origins: string[];
    readonly allowAll: boolean;
    readonly credentials: boolean;
  };

  readonly logging: {
    readonly level: string;
    readonly redactEnabled: boolean;
    /** Paths to redact from logs (used by Pino) */
    readonly redactPaths: readonly string[];
  };

  readonly http: {
    readonly bodyLimitJson: string;
    readonly bodyLimitUrlencoded: string;
    readonly trustProxyHops: number;
    readonly requestTimeoutMs: number;
    readonly shutdownTimeoutMs: number;
  };

  readonly httpClient: {
    readonly timeoutMs: number;
    readonly maxRetries: number;
  };

  readonly health: {
    readonly path: string;
    readonly readinessPath: string;
  };

  readonly cookie: {
    readonly secure: boolean;
    readonly httpOnly: boolean;
    readonly sameSite: 'strict' | 'lax' | 'none';
  };

  readonly helmet: {
    readonly enabled: boolean;
  };

  readonly compression: {
    readonly enabled: boolean;
    readonly threshold: number;
  };
}

// ============================================
// Helpers
// ============================================

/**
 * Convert a human-readable duration string (e.g. "15m", "7d", "1h", "30s", "2w")
 * to seconds. Throws if the format is invalid (should never happen because
 * the env schema already validates the format).
 */
function parseDurationToSeconds(duration: string): number {
  const match = duration.match(/^(\d+)(s|m|h|d|w)$/);
  if (!match) {
    throw new Error(`Invalid duration format: "${duration}"`);
  }

  const value = parseInt(match[1]!, 10);
  const unit = match[2];

  switch (unit) {
    case 's':
      return value;
    case 'm':
      return value * 60;
    case 'h':
      return value * 3600;
    case 'd':
      return value * 86400;
    case 'w':
      return value * 604800;
    default:
      throw new Error(`Unknown duration unit: "${unit}"`);
  }
}

/**
 * Deep-freeze a config object to prevent accidental mutation.
 * Recursively freezes nested objects and arrays.
 */
function deepFreeze<T>(value: T): Readonly<T> {
  if (value === null || typeof value !== 'object') {
    return value;
  }

  if (Array.isArray(value)) {
    value.forEach(deepFreeze);
  } else {
    for (const key of Object.keys(value as Record<string, unknown>)) {
      deepFreeze((value as Record<string, unknown>)[key]);
    }
  }

  return Object.freeze(value);
}

/**
 * Build the AppConfig from a validated Environment.
 */
function buildConfig(env: Environment): AppConfig {
  const isProduction = env.NODE_ENV === 'production';
  const isDevelopment = env.NODE_ENV === 'development';
  const isTest = env.NODE_ENV === 'test';

  const accessTtlSeconds = parseDurationToSeconds(env.JWT_ACCESS_EXPIRES_IN);
  const refreshTtlSeconds = parseDurationToSeconds(env.JWT_REFRESH_EXPIRES_IN);

  return {
    app: {
      name: env.APP_NAME,
      version: env.APP_VERSION,
      env: env.NODE_ENV,
      port: env.PORT,
      host: env.HOST,
      isProduction,
      isDevelopment,
      isTest
    },

    database: {
      url: env.DATABASE_URL,
      poolMax: env.DATABASE_POOL_MAX,
      poolTimeoutMs: env.DATABASE_POOL_TIMEOUT_MS,
      logging: env.DATABASE_LOGGING
    },

    jwt: {
      accessSecret: env.JWT_ACCESS_SECRET,
      refreshSecret: env.JWT_REFRESH_SECRET,
      accessExpiresIn: env.JWT_ACCESS_EXPIRES_IN,
      refreshExpiresIn: env.JWT_REFRESH_EXPIRES_IN,
      accessTtlSeconds,
      accessTtlMs: accessTtlSeconds * 1000,
      refreshTtlSeconds,
      refreshTtlMs: refreshTtlSeconds * 1000,
      issuer: env.JWT_ISSUER,
      audience: env.JWT_AUDIENCE
    },

    bcrypt: {
      saltRounds: env.BCRYPT_SALT_ROUNDS
    },

    rateLimit: {
      windowMs: env.RATE_LIMIT_WINDOW_MS,
      max: env.RATE_LIMIT_MAX,
      authMax: env.AUTH_RATE_LIMIT_MAX,
      trustProxy: env.RATE_LIMIT_TRUST_PROXY
    },

    cors: {
      origins: env.CORS_ORIGINS,
      allowAll: env.CORS_ORIGINS.includes('*'),
      credentials: env.CORS_CREDENTIALS
    },

    logging: {
      level: env.LOG_LEVEL,
      redactEnabled: env.LOG_REDACT_ENABLED,
      redactPaths: [
        '*.password',
        '*.passwordHash',
        '*.token',
        '*.refreshToken',
        '*.accessToken',
        '*.secret',
        '*.authorization',
        '*.cookie',
        '*.set-cookie'
      ] as readonly string[]
    },

    http: {
      bodyLimitJson: env.BODY_LIMIT_JSON,
      bodyLimitUrlencoded: env.BODY_LIMIT_URLENCODED,
      trustProxyHops: env.TRUST_PROXY_HOPS,
      requestTimeoutMs: env.REQUEST_TIMEOUT_MS,
      shutdownTimeoutMs: env.SHUTDOWN_TIMEOUT_MS
    },

    httpClient: {
      timeoutMs: env.HTTP_CLIENT_TIMEOUT_MS,
      maxRetries: env.HTTP_CLIENT_MAX_RETRIES
    },

    health: {
      path: env.HEALTH_CHECK_PATH,
      readinessPath: env.READINESS_CHECK_PATH
    },

    cookie: {
      secure: env.COOKIE_SECURE,
      httpOnly: env.COOKIE_HTTP_ONLY,
      sameSite: env.COOKIE_SAME_SITE
    },

    helmet: {
      enabled: env.HELMET_ENABLED
    },

    compression: {
      enabled: env.COMPRESSION_ENABLED,
      threshold: env.COMPRESSION_THRESHOLD
    }
  };
}

// ============================================
// Public API
// ============================================

let cachedConfig: AppConfig | null = null;

/**
 * Get the application configuration.
 * Loads the environment on first call, then returns a cached, frozen instance.
 *
 * @throws Error if environment is invalid
 */
export function getConfig(): AppConfig {
  if (cachedConfig) {
    return cachedConfig;
  }

  const env = getEnvironment();
  cachedConfig = deepFreeze(buildConfig(env));
  return cachedConfig;
}

/**
 * Reset the cached config. Useful for tests that modify process.env.
 */
export function resetConfigCache(): void {
  cachedConfig = null;
}

/**
 * Get a snapshot of the config for logging purposes.
 * Sensitive fields (secrets) are masked.
 */
export function getConfigSnapshot(): Record<string, unknown> {
  const config = getConfig();

  return {
    app: config.app,
    database: {
      ...config.database,
      url: maskUrl(config.database.url)
    },
    jwt: {
      accessExpiresIn: config.jwt.accessExpiresIn,
      refreshExpiresIn: config.jwt.refreshExpiresIn,
      accessTtlSeconds: config.jwt.accessTtlSeconds,
      refreshTtlSeconds: config.jwt.refreshTtlSeconds,
      issuer: config.jwt.issuer,
      audience: config.jwt.audience,
      accessSecret: maskSecret(config.jwt.accessSecret),
      refreshSecret: maskSecret(config.jwt.refreshSecret)
    },
    bcrypt: config.bcrypt,
    rateLimit: config.rateLimit,
    cors: config.cors,
    logging: config.logging,
    http: config.http,
    httpClient: config.httpClient,
    health: config.health,
    cookie: config.cookie,
    helmet: config.helmet,
    compression: config.compression
  };
}

/**
 * Mask a secret, showing only the first and last 4 characters.
 */
function maskSecret(secret: string): string {
  if (secret.length <= 8) {
    return '***';
  }
  return `${secret.slice(0, 4)}...${secret.slice(-4)}`;
}

/**
 * Mask the password portion of a database URL.
 * Example: postgresql://user:secret@host:5432/db → postgresql://user:***@host:5432/db
 */
function maskUrl(url: string): string {
  return url.replace(/\/\/([^:]+):([^@]+)@/, '//$1:***@');
}
