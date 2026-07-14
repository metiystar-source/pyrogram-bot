/**
 * config.ts
 *
 * Central application configuration.
 *
 * Purpose:
 * - Aggregates all configuration values in one typed object
 * - Decouples other modules from direct env var access
 * - Provides derived values (e.g. TTLs converted to numbers)
 *
 * SOLID:
 * - Single Responsibility: holds configuration
 */

import { getEnvironment } from './environment.js';

export interface AppConfig {
  readonly app: {
    readonly env: 'development' | 'production' | 'test';
    readonly port: number;
    readonly host: string;
    readonly isProduction: boolean;
    readonly isDevelopment: boolean;
    readonly isTest: boolean;
  };
  readonly database: {
    readonly url: string;
  };
  readonly jwt: {
    readonly accessSecret: string;
    readonly refreshSecret: string;
    readonly accessExpiresIn: string;
    readonly refreshExpiresIn: string;
    readonly accessTtlSeconds: number;
    readonly refreshTtlMs: number;
  };
  readonly bcrypt: {
    readonly saltRounds: number;
  };
  readonly rateLimit: {
    readonly windowMs: number;
    readonly max: number;
    readonly authMax: number;
  };
  readonly cors: {
    readonly origins: string[];
  };
  readonly logging: {
    readonly level: string;
  };
  readonly health: {
    readonly path: string;
  };
}

let cachedConfig: AppConfig | null = null;

/**
 * Convert a human-readable duration string (e.g. "15m", "7d", "1h") to seconds.
 */
function parseDurationToSeconds(duration: string): number {
  const match = duration.match(/^(\d+)([smhd])$/);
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
    default:
      throw new Error(`Unknown duration unit: "${unit}"`);
  }
}

function parseDurationToMs(duration: string): number {
  return parseDurationToSeconds(duration) * 1000;
}

export function getConfig(): AppConfig {
  if (cachedConfig) {
    return cachedConfig;
  }

  const env = getEnvironment();

  cachedConfig = {
    app: {
      env: env.NODE_ENV,
      port: env.PORT,
      host: env.HOST,
      isProduction: env.NODE_ENV === 'production',
      isDevelopment: env.NODE_ENV === 'development',
      isTest: env.NODE_ENV === 'test'
    },
    database: {
      url: env.DATABASE_URL
    },
    jwt: {
      accessSecret: env.JWT_ACCESS_SECRET,
      refreshSecret: env.JWT_REFRESH_SECRET,
      accessExpiresIn: env.JWT_ACCESS_EXPIRES_IN,
      refreshExpiresIn: env.JWT_REFRESH_EXPIRES_IN,
      accessTtlSeconds: parseDurationToSeconds(env.JWT_ACCESS_EXPIRES_IN),
      refreshTtlMs: parseDurationToMs(env.JWT_REFRESH_EXPIRES_IN)
    },
    bcrypt: {
      saltRounds: env.BCRYPT_SALT_ROUNDS
    },
    rateLimit: {
      windowMs: env.RATE_LIMIT_WINDOW_MS,
      max: env.RATE_LIMIT_MAX,
      authMax: env.AUTH_RATE_LIMIT_MAX
    },
    cors: {
      origins: env.CORS_ORIGINS
    },
    logging: {
      level: env.LOG_LEVEL
    },
    health: {
      path: env.HEALTH_CHECK_PATH
    }
  };

  return cachedConfig;
}
