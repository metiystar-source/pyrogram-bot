/**
 * health.routes.ts
 *
 * Health check endpoint.
 *
 * Purpose:
 * - Returns 200 if the service is running
 * - Used by Docker HEALTHCHECK and Railway healthcheck
 * - Optionally checks DB connectivity (deep health check)
 */

import { Router, Request, Response } from 'express';

export function createHealthRoutes(): Router {
  const router = Router();

  // Shallow health check (process is alive)
  router.get('/health', (_req: Request, res: Response) => {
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
  router.get('/ready', (_req: Request, res: Response) => {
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
