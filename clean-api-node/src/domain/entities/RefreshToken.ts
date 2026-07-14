/**
 * RefreshToken.ts
 *
 * Refresh token aggregate root.
 *
 * Purpose:
 * - Represents a refresh token issued to a user
 * - Tracks expiration and revocation status
 * - Used by the auth flow to issue new access tokens
 *
 * Invariants:
 * - Token value is unique
 * - Once revoked, cannot be used again
 * - Once expired, cannot be used again
 *
 * SOLID:
 * - Single Responsibility: represents a refresh token and its lifecycle
 */

import { Entity } from './base/Entity.js';
import { randomUUID } from 'node:crypto';

export interface RefreshTokenProps {
  id?: string;
  token: string;
  userId: string;
  expiresAt: Date;
  isRevoked?: boolean;
  createdAt?: Date;
  updatedAt?: Date;
}

export class RefreshToken extends Entity<string> {
  private _token: string;
  private _userId: string;
  private _expiresAt: Date;
  private _isRevoked: boolean;

  constructor(props: RefreshTokenProps) {
    super({
      id: props.id,
      createdAt: props.createdAt,
      updatedAt: props.updatedAt
    });
    this._token = props.token;
    this._userId = props.userId;
    this._expiresAt = props.expiresAt;
    this._isRevoked = props.isRevoked ?? false;
  }

  // ==================== Getters ====================

  public get token(): string {
    return this._token;
  }

  public get userId(): string {
    return this._userId;
  }

  public get expiresAt(): Date {
    return this._expiresAt;
  }

  public get isRevoked(): boolean {
    return this._isRevoked;
  }

  // ==================== Domain Methods ====================

  /**
   * Factory method for creating a new refresh token.
   * @param userId - the user this token belongs to
   * @param ttlMs - time-to-live in milliseconds
   */
  public static create(userId: string, ttlMs: number): RefreshToken {
    const expiresAt = new Date(Date.now() + ttlMs);
    return new RefreshToken({
      token: randomUUID(),
      userId,
      expiresAt
    });
  }

  /**
   * Check if the token is expired.
   */
  public isExpired(): boolean {
    return this._expiresAt.getTime() < Date.now();
  }

  /**
   * Check if the token is still usable (not revoked and not expired).
   */
  public isValid(): boolean {
    return !this._isRevoked && !this.isExpired();
  }

  /**
   * Revoke this token (can be called only once effectively).
   */
  public revoke(): void {
    if (this._isRevoked) {
      return;
    }
    this._isRevoked = true;
    this.touch();
  }

  // ==================== Serialization ====================

  public toJSON(): Record<string, unknown> {
    return {
      ...super.toJSON(),
      token: this._token,
      userId: this._userId,
      expiresAt: this._expiresAt.toISOString(),
      isRevoked: this._isRevoked
    };
  }
}
