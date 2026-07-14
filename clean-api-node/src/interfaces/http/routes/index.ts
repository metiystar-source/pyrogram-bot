/**
 * index.ts (Routes aggregator)
 *
 * Combines all route modules into a single Express router.
 *
 * Purpose:
 * - Centralizes route registration
 * - Mounts all routes under /api/v1
 * - Adds health check routes at root level
 *
 * SOLID:
 * - Single Responsibility: only aggregates routes
 */

import { Router } from 'express';
import { AuthController } from '../controllers/AuthController.js';
import { UserController } from '../controllers/UserController.js';
import { ITokenService } from '../../../application/ports/ITokenService.js';
import { createAuthRoutes } from './auth.routes.js';
import { createUserRoutes } from './user.routes.js';
import { createHealthRoutes } from './health.routes.js';

export interface RouteDependencies {
  authController: AuthController;
  userController: UserController;
  tokenService: ITokenService;
}

export function createRouter(deps: RouteDependencies): Router {
  const router = Router();

  // Health routes at root level (no /api prefix)
  router.use(createHealthRoutes());

  // API v1 routes
  const apiV1 = Router();
  apiV1.use('/auth', createAuthRoutes(deps.authController));
  apiV1.use('/users', createUserRoutes(deps.userController, deps.tokenService));
  router.use('/api/v1', apiV1);

  // 404 handler for unknown routes
  router.use((req, res) => {
    res.status(404).json({
      success: false,
      error: {
        code: 'NOT_FOUND',
        message: `Route ${req.method} ${req.path} not found`
      }
    });
  });

  return router;
}
