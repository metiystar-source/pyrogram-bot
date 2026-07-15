/**
 * validate.middleware.ts
 *
 * Generic validation middleware using Zod schemas.
 *
 * Purpose:
 * - Validates req.body, req.query, req.params against a Zod schema
 * - On success, replaces the validated fields with parsed (and transformed) values
 * - On failure, throws ZodError (caught by error middleware → 400)
 *
 * Usage:
 *   router.post('/register', validate(registerRequestSchema), controller.register);
 *
 * SOLID:
 * - Single Responsibility: only validates request shape
 * - Open/Closed: works with any Zod schema
 */

import { Request, Response, NextFunction } from 'express';
import { ZodSchema } from 'zod';

export interface RequestSchema {
  body?: ZodSchema;
  query?: ZodSchema;
  params?: ZodSchema;
}

export function validate(schema: RequestSchema) {
  return (req: Request, _res: Response, next: NextFunction): void => {
    try {
      if (schema.body) {
        req.body = schema.body.parse(req.body);
      }
      if (schema.query) {
        req.query = schema.query.parse(req.query) as Record<string, unknown> as typeof req.query;
      }
      if (schema.params) {
        req.params = schema.params.parse(req.params) as Record<string, unknown> as typeof req.params;
      }
      next();
    } catch (error) {
      next(error);
    }
  };
}
