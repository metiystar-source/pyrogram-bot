/**
 * user.routes.ts
 *
 * Express router for user profile endpoints.
 *
 * Endpoints:
 *   GET    /users/me   — Authenticated
 *   PATCH  /users/me   — Authenticated
 *
 * SOLID:
 * - Single Responsibility: only route registration
 */

import { Router } from 'express';
import { UserController } from '../controllers/UserController.js';
import { authMiddleware } from '../middlewares/auth.middleware.js';
import { validate } from '../middlewares/validate.middleware.js';
import { generalRateLimiter } from '../middlewares/rate-limit.middleware.js';
import { updateUserRequestSchema } from '../schemas/user.schema.js';
import { ITokenService } from '../../../application/ports/ITokenService.js';

export function createUserRoutes(
  controller: UserController,
  tokenService: ITokenService
): Router {
  const router = Router();

  // All user endpoints require authentication
  router.use(authMiddleware(tokenService));
  router.use(generalRateLimiter());

  router.get('/me', controller.getProfile);

  router.patch(
    '/me',
    validate({ body: updateUserRequestSchema.shape.body }),
    controller.updateProfile
  );

  return router;
}
