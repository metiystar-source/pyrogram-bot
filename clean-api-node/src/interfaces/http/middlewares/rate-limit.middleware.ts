/**
 * rate-limit.middleware.ts
 *
 * Rate limiting middleware using express-rate-limit.
 *
 * Purpose:
 * - Protects endpoints from brute-force attacks
 * - Different limits for auth endpoints (stricter) vs general API
 * - Returns 429 Too Many Requests when exceeded
 *
 * SOLID:
 * - Single Responsibility: only rate limiting
 */

import rateLimit from 'express-rate-limit';
import { getConfig } from '../../../infrastructure/config/config.js';

/**
 * General API rate limiter.
 */
export function generalRateLimiter() {
  const config = getConfig();
  return rateLimit({
    windowMs: config.rateLimit.windowMs,
    max: config.rateLimit.max,
    standardHeaders: true,
    legacyHeaders: false,
    message: {
      success: false,
      error: {
        code: 'RATE_LIMIT_EXCEEDED',
        message: 'Too many requests, please try again later.'
      }
    }
  });
}

/**
 * Stricter rate limiter for auth endpoints (login, register).
 */
export function authRateLimiter() {
  const config = getConfig();
  return rateLimit({
    windowMs: config.rateLimit.windowMs,
    max: config.rateLimit.authMax,
    standardHeaders: true,
    legacyHeaders: false,
    message: {
      success: false,
      error: {
        code: 'RATE_LIMIT_EXCEEDED',
        message: 'Too many authentication attempts, please try again later.'
      }
    }
  });
}
