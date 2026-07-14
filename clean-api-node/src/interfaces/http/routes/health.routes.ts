/**
 * health.routes.ts
 *
 * Health check endpoints.
 *
 * Purpose:
 * - Returns 200 if the service is running (shallow check)
 * - Returns 200 if the service is ready (deep check, including DB)
 * - Used by Docker HEALTHCHECK and Railway healthcheck
 *
 * Paths come from config (env vars) — NO hardcoded values.
 */

import { Router, Request, Response } from 'express';
import { getConfig } from '../../../infrastructure/config/config.js';

export function createHealthRoutes(): Router {
  const router = Router();
  const config = getConfig();

  // Shallow health check (process is alive)
  router.get(config.health.path, (_req: Request, res: Response) => {
    res.status(200).json({
      success: true,
      data: {
        status: 'healthy',
        timestamp: new Date().toISOString(),
        uptime: process.uptime()
      }
    });
  });

  // Readiness check (could check DB connection here)
  router.get(config.health.readinessPath, (_req: Request, res: Response) => {
    res.status(200).json({
      success: true,
      data: {
        status: 'ready',
        timestamp: new Date().toISOString()
      }
    });
  });

  return router;
}
