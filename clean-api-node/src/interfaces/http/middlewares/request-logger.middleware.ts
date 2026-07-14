/**
 * request-logger.middleware.ts
 *
 * Logs each incoming HTTP request and its response.
 *
 * Purpose:
 * - Structured logging of method, path, status, duration
 * - Useful for debugging and monitoring
 * - Uses Pino HTTP for high performance
 *
 * SOLID:
 * - Single Responsibility: only logs requests
 */

import { Request, Response, NextFunction } from 'express';
import { ILogger } from '../../../application/ports/ILogger.js';

export function requestLoggerMiddleware(logger: ILogger) {
  return (req: Request, res: Response, next: NextFunction): void => {
    const startTime = Date.now();
    const { method, originalUrl: url } = req;

    logger.info('Incoming request', { method, url });

    // Log response when it finishes
    res.on('finish', () => {
      const duration = Date.now() - startTime;
      const { statusCode } = res;

      const level = statusCode >= 500 ? 'error' : statusCode >= 400 ? 'warn' : 'info';
      logger[level]('Request completed', {
        method,
        url,
        statusCode,
        durationMs: duration
      });
    });

    next();
  };
}
