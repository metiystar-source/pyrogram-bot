/**
 * IRefreshTokenRepository.ts
 *
 * Contract for persisting refresh tokens.
 *
 * Refresh tokens have a different lifecycle than users:
 * - They expire
 * - They can be revoked individually or in bulk
 * - They are looked up by token value (not by id)
 *
 * SOLID:
 * - Interface Segregation: separated from IUserRepository
 */

import { RefreshToken } from '../entities/RefreshToken.js';

export interface IRefreshTokenRepository {
  /** Save a new refresh token */
  save(token: RefreshToken): Promise<RefreshToken>;

  /** Find a refresh token by its string value */
  findByToken(token: string): Promise<RefreshToken | null>;

  /** Revoke a specific refresh token */
  revoke(token: string): Promise<void>;

  /** Revoke all refresh tokens for a user (e.g. on logout-all, password change) */
  revokeAllForUser(userId: string): Promise<void>;

  /** Delete expired tokens (cleanup job) */
  deleteExpired(): Promise<number>;
}
