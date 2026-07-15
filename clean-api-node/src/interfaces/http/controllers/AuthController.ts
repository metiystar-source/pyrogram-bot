/**
 * AuthController.ts
 *
 * HTTP controller for authentication endpoints.
 *
 * Purpose:
 * - Translates HTTP requests into use case calls
 * - Returns standardized responses via ApiResponse
 * - Has NO business logic — only orchestration
 *
 * Endpoints:
 *   POST /auth/register
 *   POST /auth/login
 *   POST /auth/refresh
 *   POST /auth/logout
 *
 * SOLID:
 * - Single Responsibility: only HTTP layer coordination
 * - Dependency Inversion: depends on use cases (application layer)
 */

import { Request, Response, NextFunction } from 'express';
import { ApiResponse } from '../presenters/ApiResponse.js';
import { AuthApplicationService } from '../../../application/services/AuthApplicationService.js';

export class AuthController {
  constructor(private readonly authService: AuthApplicationService) {}

  /**
   * POST /auth/register
   */
  register = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const { email, password, name } = req.body;
      const result = await this.authService.register({ email, password, name });
      ApiResponse.created(res, result);
    } catch (error) {
      next(error);
    }
  };

  /**
   * POST /auth/login
   */
  login = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const { email, password } = req.body;
      const result = await this.authService.login({ email, password });
      ApiResponse.success(res, result);
    } catch (error) {
      next(error);
    }
  };

  /**
   * POST /auth/refresh
   */
  refresh = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const { refreshToken } = req.body;
      const result = await this.authService.refresh({ refreshToken });
      ApiResponse.success(res, result);
    } catch (error) {
      next(error);
    }
  };

  /**
   * POST /auth/logout
   */
  logout = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const { refreshToken } = req.body;
      await this.authService.logout({ refreshToken });
      ApiResponse.noContent(res);
    } catch (error) {
      next(error);
    }
  };
}
