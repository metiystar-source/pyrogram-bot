/**
 * request-logger.middleware.ts
 *
 * Logs each incoming HTTP request and its response with full tracing.
 *
 * Purpose:
 * - Structured logging of method, path, status, duration
 * - Sets up the per-request LogContext (requestId, IP, userAgent)
 * - Logs request start AND completion (with status and duration)
 * - Uses appropriate log level based on response status
 *
 * SOLID:
 * - Single Responsibility: only logs HTTP requests
 */

import { Request, Response, NextFunction } from 'express';
import { randomUUID } from 'node:crypto';
import type { ILogger } from '../../../application/ports/ILogger.js';
import { logContext } from '../../../infrastructure/logger/LogContext.js';

export function requestLoggerMiddleware(logger: ILogger) {
  return (req: Request, res: Response, next: NextFunction): void => {
    const startTime = Date.now();
    const { method, originalUrl: url } = req;

    // Generate or extract a request ID
    const requestId =
      (req.headers['x-request-id'] as string | undefined) ?? randomUUID();

    // Extract client info
    const ip = req.ip ?? req.socket.remoteAddress ?? 'unknown';
    const userAgent = req.headers['user-agent'] ?? 'unknown';

    // Set up the per-request log context
    // All logs inside this request (even after awaits) will include these fields
    logContext.run(
      {
        requestId,
        ip,
        userAgent,
        traceId: (req.headers['x-trace-id'] as string | undefined) ?? requestId
      },
      () => {
        const requestLogger = logger.child({
          requestId,
          operation: 'http.request'
        });

        // Log request start
        requestLogger.info('Incoming request', {
          category: 'http',
          method,
          url,
          ip,
          userAgent,
          query: Object.keys(req.query).length > 0 ? req.query : undefined
        });

        // Log response when it finishes
        res.on('finish', () => {
          const duration = Date.now() - startTime;
          const { statusCode } = res;

          // Choose log level based on status code
          const level = statusCode >= 500 ? 'error' : statusCode >= 400 ? 'warn' : 'info';

          requestLogger[level]('Request completed', {
            category: 'http',
            method,
            url,
            statusCode,
            durationMs: duration,
            responseSize: res.getHeader('content-length')
              ? Number(res.getHeader('content-length'))
              : undefined
          });
        });

        // Attach requestId to response headers for client-side correlation
        res.setHeader('X-Request-Id', requestId);

        next();
      }
    );
  };
}
