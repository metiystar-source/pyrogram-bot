/**
 * GetUserProfileUseCase.ts
 *
 * Use case: Fetch a user's profile by ID.
 *
 * Flow:
 * 1. Find user by id
 * 2. Map to UserProfileDto (excludes sensitive fields)
 * 3. Return
 *
 * SOLID:
 * - Single Responsibility: only fetches and maps user profile
 */

import { UserNotFoundError } from '../../../domain/errors/UserNotFoundError.js';
import { IUserRepository } from '../../../domain/repositories/IUserRepository.js';
import { ILogger } from '../../ports/ILogger.js';
import { UserProfileDto } from '../../dtos/user/UserProfileDto.js';

export class GetUserProfileUseCase {
  constructor(
    private readonly userRepository: IUserRepository,
    private readonly logger: ILogger
  ) {}

  async execute(userId: string): Promise<UserProfileDto> {
    this.logger.info('GetUserProfileUseCase.execute', { userId });

    const user = await this.userRepository.findById(userId);
    if (!user) {
      throw new UserNotFoundError(userId);
    }

    return {
      id: user.id,
      email: user.email.value,
      name: user.name,
      role: user.role,
      isActive: user.isActive,
      createdAt: user.createdAt.toISOString(),
      updatedAt: user.updatedAt.toISOString()
    };
  }
}
