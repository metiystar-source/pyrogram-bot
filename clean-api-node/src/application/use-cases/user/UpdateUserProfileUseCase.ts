/**
 * UpdateUserProfileUseCase.ts
 *
 * Use case: Update a user's profile (name, email).
 *
 * Flow:
 * 1. Find user by id
 * 2. If email is provided, create Email VO and update
 * 3. If name is provided, validate and update
 * 4. Persist via repository
 * 5. Return updated UserProfileDto
 *
 * SOLID:
 * - Single Responsibility: only updates profile
 */

import { Email } from '../../../domain/value-objects/Email.js';
import { UserAlreadyExistsError } from '../../../domain/errors/UserAlreadyExistsError.js';
import { UserNotFoundError } from '../../../domain/errors/UserNotFoundError.js';
import { IUserRepository } from '../../../domain/repositories/IUserRepository.js';
import { ILogger } from '../../ports/ILogger.js';
import { UpdateUserProfileDto } from '../../dtos/user/UpdateUserProfileDto.js';
import { UserProfileDto } from '../../dtos/user/UserProfileDto.js';

export class UpdateUserProfileUseCase {
  constructor(
    private readonly userRepository: IUserRepository,
    private readonly logger: ILogger
  ) {}

  async execute(userId: string, dto: UpdateUserProfileDto): Promise<UserProfileDto> {
    this.logger.info('UpdateUserProfileUseCase.execute', { userId });

    // 1. Find user
    const user = await this.userRepository.findById(userId);
    if (!user) {
      throw new UserNotFoundError(userId);
    }

    // 2. Update email if provided
    if (dto.email) {
      const newEmail = Email.create(dto.email);
      if (newEmail.value !== user.email.value) {
        const exists = await this.userRepository.existsByEmail(newEmail.value);
        if (exists) {
          throw new UserAlreadyExistsError(newEmail.value);
        }
        user.changeEmail(newEmail);
      }
    }

    // 3. Update name if provided
    if (dto.name) {
      user.updateName(dto.name);
    }

    // 4. Persist
    const saved = await this.userRepository.save(user);

    // 5. Return DTO
    return {
      id: saved.id,
      email: saved.email.value,
      name: saved.name,
      role: saved.role,
      isActive: saved.isActive,
      createdAt: saved.createdAt.toISOString(),
      updatedAt: saved.updatedAt.toISOString()
    };
  }
}
