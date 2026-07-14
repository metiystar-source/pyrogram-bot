/**
 * auth.middleware.ts
 *
 * Authentication middleware.
 *
 * Purpose:
 * - Extracts the Bearer token from the Authorization header
 * - Verifies the token via ITokenService
 * - Attaches the decoded user payload to req.user
 * - Returns 401 if missing or invalid
 *
 * SOLID:
 * - Single Responsibility: only authenticates the request
 * - Dependency Inversion: depends on ITokenService port
 */

import { Request, Response, NextFunction } from 'express';
import { ITokenService } from '../../../application/ports/ITokenService.js';
import { TokenInvalidError } from '../../../domain/errors/TokenError.js';
import { ApiResponse } from '../presenters/ApiResponse.js';
import { logContext } from '../../../infrastructure/logger/LogContext.js';

export interface AuthenticatedUser {
  id: string;
  email: string;
  role: string;
}

export function authMiddleware(tokenService: ITokenService) {
  return async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const authHeader = req.headers.authorization;

      if (!authHeader || !authHeader.startsWith('Bearer ')) {
        ApiResponse.error(res, 'UNAUTHORIZED', 'Missing or invalid Authorization header', 401);
        return;
      }

      const token = authHeader.slice(7).trim();
      if (!token) {
        ApiResponse.error(res, 'UNAUTHORIZED', 'Empty token', 401);
        return;
      }

      const payload = await tokenService.verifyAccessToken(token);

      // Attach to request (typed via express.d.ts augmentation)
      req.user = {
        id: payload.userId,
        email: payload.email,
        role: payload.role
      } as AuthenticatedUser;

      // Enrich the log context with the authenticated user ID
      // All subsequent logs in this request will include userId
      logContext.update({ userId: payload.userId });

      next();
    } catch (error) {
      if (error instanceof TokenInvalidError) {
        ApiResponse.error(res, 'UNAUTHORIZED', 'Invalid or expired token', 401);
        return;
      }
      next(error);
    }
  };
}
