/**
 * UserController.ts
 *
 * HTTP controller for user profile endpoints.
 *
 * Endpoints:
 *   GET    /users/me
 *   PATCH  /users/me
 *
 * SOLID:
 * - Single Responsibility: only HTTP coordination
 */

import { Request, Response, NextFunction } from 'express';
import { ApiResponse } from '../presenters/ApiResponse.js';
import { GetUserProfileUseCase } from '../../../application/use-cases/user/GetUserProfileUseCase.js';
import { UpdateUserProfileUseCase } from '../../../application/use-cases/user/UpdateUserProfileUseCase.js';

export class UserController {
  constructor(
    private readonly getUserProfileUseCase: GetUserProfileUseCase,
    private readonly updateUserProfileUseCase: UpdateUserProfileUseCase
  ) {}

  /**
   * GET /users/me
   */
  getProfile = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const userId = req.user?.id;
      if (!userId) {
        throw new Error('Authenticated user not found on request');
      }
      const profile = await this.getUserProfileUseCase.execute(userId);
      ApiResponse.success(res, profile);
    } catch (error) {
      next(error);
    }
  };

  /**
   * PATCH /users/me
   */
  updateProfile = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const userId = req.user?.id;
      if (!userId) {
        throw new Error('Authenticated user not found on request');
      }
      const { name, email } = req.body;
      const profile = await this.updateUserProfileUseCase.execute(userId, { name, email });
      ApiResponse.success(res, profile);
    } catch (error) {
      next(error);
    }
  };
}
