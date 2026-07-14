/**
 * LogoutUserUseCase.ts
 *
 * Use case: Revoke a refresh token (logout).
 *
 * Flow:
 * 1. Find the refresh token
 * 2. Revoke it
 *
 * Note: Access tokens cannot be revoked (stateless JWT).
 * The client should discard them. They will expire naturally (short TTL).
 *
 * SOLID:
 * - Single Responsibility: only handles logout
 */

import { IRefreshTokenRepository } from '../../../domain/repositories/IRefreshTokenRepository.js';
import { ILogger } from '../../ports/ILogger.js';
import { LogoutUserDto } from '../../dtos/auth/LogoutUserDto.js';

export class LogoutUserUseCase {
  constructor(
    private readonly refreshTokenRepository: IRefreshTokenRepository,
    private readonly logger: ILogger
  ) {}

  async execute(dto: LogoutUserDto): Promise<void> {
    this.logger.info('LogoutUserUseCase.execute');

    await this.refreshTokenRepository.revoke(dto.refreshToken);

    this.logger.info('Refresh token revoked');
  }
}
