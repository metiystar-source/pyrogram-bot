/**
 * asyncHandler.ts
 *
 * Wraps an async Express handler to forward rejections to next().
 *
 * Purpose:
 * - Avoids try/catch boilerplate in controllers
 * - Ensures promise rejections reach the error middleware
 *
 * Usage:
 *   router.get('/x', asyncHandler(async (req, res) => { ... }));
 *
 * SOLID:
 * - Single Responsibility: only wraps async handlers
 */

import { Request, Response, NextFunction, RequestHandler } from 'express';

export function asyncHandler(
  fn: (req: Request, res: Response, next: NextFunction) => Promise<void>
): RequestHandler {
  return (req, res, next) => {
    Promise.resolve(fn(req, res, next)).catch(next);
  };
}
