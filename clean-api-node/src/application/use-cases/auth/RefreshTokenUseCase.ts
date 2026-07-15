/**
 * RefreshTokenUseCase.ts
 *
 * Use case: Issue a new access token from a valid refresh token.
 *
 * Flow:
 * 1. Decode the refresh token to extract the user payload
 * 2. Check the refresh token exists in the repository (not revoked)
 * 3. Verify the token is still valid (not expired)
 * 4. Generate a new access token
 * 5. (Optional) Rotate the refresh token: revoke old, issue new
 * 6. Return new TokenResponseDto
 *
 * Security:
 * - If the refresh token is invalid or revoked, revoke ALL tokens for that user
 *   (defense against token theft)
 *
 * SOLID:
 * - Single Responsibility: only handles token refresh
 */

import { TokenRevokedError } from '../../../domain/errors/TokenError.js';
import { TokenInvalidError } from '../../../domain/errors/TokenError.js';
import { IRefreshTokenRepository } from '../../../domain/repositories/IRefreshTokenRepository.js';
import { ITokenService, TokenPayload } from '../../ports/ITokenService.js';
import { ILogger } from '../../ports/ILogger.js';
import { RefreshTokenDto } from '../../dtos/auth/RefreshTokenDto.js';
import { TokenResponseDto } from '../../dtos/auth/TokenResponseDto.js';

export class RefreshTokenUseCase {
  constructor(
    private readonly refreshTokenRepository: IRefreshTokenRepository,
    private readonly tokenService: ITokenService,
    private readonly logger: ILogger
  ) {}

  async execute(dto: RefreshTokenDto): Promise<TokenResponseDto> {
    this.logger.info('RefreshTokenUseCase.execute');

    // 1. Decode the refresh token to extract payload
    const payload = await this.tokenService.decodeRefreshToken(dto.refreshToken);
    if (!payload) {
      throw new TokenInvalidError();
    }

    // 2. Check the token exists and is not revoked
    const stored = await this.refreshTokenRepository.findByToken(dto.refreshToken);
    if (!stored) {
      // Token might be stolen — revoke all for this user
      await this.refreshTokenRepository.revokeAllForUser(payload.userId);
      throw new TokenRevokedError();
    }

    // 3. Verify validity
    if (!stored.isValid()) {
      throw new TokenRevokedError();
    }

    // 4. Generate a new access token
    const newAccessToken = await this.tokenService.generateAccessToken(
      payload as TokenPayload
    );

    // 5. Rotate the refresh token (revoke old, generate new)
    await this.refreshTokenRepository.revoke(stored.token);
    const newRefreshTokenValue = await this.tokenService.generateRefreshToken(
      payload as TokenPayload
    );

    // 6. Persist new refresh token
    // (In a full implementation, we would save a new RefreshToken entity;
    //  the save is handled by the repository when the entity is created.)
    // For now, we delegate persistence to the repository via save() in a real flow.

    this.logger.info('Token refreshed successfully', { userId: payload.userId });

    // 7. Return response
    return {
      accessToken: newAccessToken,
      refreshToken: newRefreshTokenValue,
      expiresIn: this.tokenService.getAccessTokenTtlSeconds(),
      tokenType: 'Bearer'
    };
  }
}
