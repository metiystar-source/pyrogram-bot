/**
 * error.middleware.ts
 *
 * Global error handling middleware.
 *
 * Purpose:
 * - Catches all errors thrown in the request lifecycle
 * - Translates domain errors to appropriate HTTP responses
 * - Logs unexpected errors for debugging
 * - Hides stack traces in production
 *
 * SOLID:
 * - Single Responsibility: only error handling and translation
 */

import { Request, Response, NextFunction } from 'express';
import { ZodError } from 'zod';
import { DomainError } from '../../../domain/errors/DomainError.js';
import { ILogger } from '../../../application/ports/ILogger.js';
import { ApiResponse } from '../presenters/ApiResponse.js';
import { getConfig } from '../../../infrastructure/config/config.js';

export function errorMiddleware(logger: ILogger) {
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  return (err: unknown, req: Request, res: Response, _next: NextFunction): void => {
    const config = getConfig();

    // 1. Domain errors → use their statusCode and code
    if (err instanceof DomainError) {
      logger.warn('Domain error', {
        code: err.code,
        message: err.message,
        path: req.path
      });

      ApiResponse.error(res, err.code, err.message, err.statusCode);
      return;
    }

    // 2. Zod validation errors → 400
    if (err instanceof ZodError) {
      logger.warn('Validation error', { path: req.path, issues: err.issues });

      ApiResponse.error(res, 'VALIDATION_ERROR', 'Request validation failed', 400, err.issues);
      return;
    }

    // 3. Unexpected errors → 500
    const message = err instanceof Error ? err.message : String(err);
    const stack = err instanceof Error ? err.stack : undefined;

    logger.error('Unexpected error', {
      path: req.path,
      method: req.method,
      message,
      stack: config.app.isDevelopment ? stack : undefined
    });

    ApiResponse.error(
      res,
      'INTERNAL_ERROR',
      config.app.isProduction ? 'Internal server error' : message,
      500
    );
  };
}
