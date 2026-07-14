/**
 * express.d.ts
 *
 * Type augmentation for Express.
 *
 * Purpose:
 * - Adds `req.user` for authenticated requests
 * - Adds `req.logger` for request-scoped logger
 *
 * Without this, TypeScript would reject accessing req.user
 * in controllers and middlewares.
 */

declare global {
  namespace Express {
    interface Request {
      user?: {
        id: string;
        email: string;
        role: string;
      };
      logger?: import('../../application/ports/ILogger.js').ILogger;
    }
  }
}

export {};
