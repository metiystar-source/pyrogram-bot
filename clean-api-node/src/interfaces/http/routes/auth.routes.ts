/**
 * auth.routes.ts
 *
 * Express router for authentication endpoints.
 *
 * Endpoints:
 *   POST /auth/register  — Public, strict rate limit
 *   POST /auth/login     — Public, strict rate limit
 *   POST /auth/refresh   — Public, general rate limit
 *   POST /auth/logout    — Public, general rate limit
 *
 * SOLID:
 * - Single Responsibility: only route registration
 */

import { Router } from 'express';
import { AuthController } from '../controllers/AuthController.js';
import { validate } from '../middlewares/validate.middleware.js';
import { authRateLimiter, generalRateLimiter } from '../middlewares/rate-limit.middleware.js';
import {
  registerRequestSchema,
  loginRequestSchema,
  refreshTokenRequestSchema,
  logoutRequestSchema
} from '../schemas/auth.schema.js';

export function createAuthRoutes(controller: AuthController): Router {
  const router = Router();

  // All auth endpoints are public (no auth middleware)
  // Stricter rate limiting on register/login
  router.post(
    '/register',
    authRateLimiter(),
    validate({ body: registerRequestSchema.shape.body }),
    controller.register
  );

  router.post(
    '/login',
    authRateLimiter(),
    validate({ body: loginRequestSchema.shape.body }),
    controller.login
  );

  router.post(
    '/refresh',
    generalRateLimiter(),
    validate({ body: refreshTokenRequestSchema.shape.body }),
    controller.refresh
  );

  router.post(
    '/logout',
    generalRateLimiter(),
    validate({ body: logoutRequestSchema.shape.body }),
    controller.logout
  );

  return router;
}
