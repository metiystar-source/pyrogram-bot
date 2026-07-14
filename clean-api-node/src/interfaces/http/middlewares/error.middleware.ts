/**
 * error.middleware.ts
 *
 * Global error handling middleware.
 *
 * Purpose:
 * - Catches all errors thrown in the request lifecycle
 * - Classifies errors using ErrorTaxonomy (consistent log levels and HTTP status)
 * - Logs with full context (requestId, userId, stack, cause chain)
 * - Translates errors to standardized HTTP responses via ApiResponse
 * - Hides internal details in production, exposes them in development
 *
 * SOLID:
 * - Single Responsibility: only error handling and translation
 * - Open/Closed: new error types handled via ErrorTaxonomy, not here
 */

import { Request, Response, NextFunction } from 'express';
import { DomainError } from '../../../domain/errors/DomainError.js';
import { ZodError } from 'zod';
import type { ILogger } from '../../../application/ports/ILogger.js';
import { ApiResponse } from '../presenters/ApiResponse.js';
import { getConfig } from '../../../infrastructure/config/config.js';
import { classifyError } from '../../../infrastructure/logger/ErrorTaxonomy.js';
import { logContext } from '../../../infrastructure/logger/LogContext.js';
import { serializeError } from '../../../infrastructure/logger/ErrorSerializer.js';

export function errorMiddleware(logger: ILogger) {
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  return (err: unknown, req: Request, res: Response, _next: NextFunction): void => {
    const config = getConfig();
    const classification = classifyError(err);

    // Build context for logging
    const logContextData = logContext.get();
    const errorMeta = {
      category: 'http' as const,
      error: err instanceof Error ? err : { message: String(err) },
      errorClass: classification.errorClass,
      errorCode: classification.errorCode,
      httpStatus: classification.httpStatus,
      isOperational: classification.isOperational,
      path: req.path,
      method: req.method,
      requestId: logContextData.requestId,
      userId: logContextData.userId,
      // Include stack trace in development, hide in production
      ...(config.app.isDevelopment
        ? { serializedError: serializeError(err) }
        : {})
    };

    // Log at the appropriate level based on classification
    logger[classification.logLevel](`${classification.errorClass} error`, errorMeta);

    // Build the response
    if (err instanceof DomainError) {
      // Domain errors: expose code and message (they are safe)
      ApiResponse.error(res, err.code, err.message, err.statusCode);
      return;
    }

    if (err instanceof ZodError) {
      // Validation errors: expose field-level details
      ApiResponse.error(
        res,
        'VALIDATION_ERROR',
        'Request validation failed',
        400,
        err.issues.map((issue) => ({
          path: issue.path.join('.'),
          message: issue.message
        }))
      );
      return;
    }

    // All other errors: hide internal details in production
    const message = classification.shouldExposeDetails
      ? err instanceof Error
        ? err.message
        : String(err)
      : config.app.isProduction
        ? 'Internal server error'
        : err instanceof Error
          ? err.message
          : String(err);

    ApiResponse.error(res, classification.errorCode, message, classification.httpStatus);
  };
}
