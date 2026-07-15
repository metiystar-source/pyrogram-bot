/**
 * RefreshToken entity unit tests.
 */

import { describe, it, expect } from 'vitest';
import { RefreshToken } from '../../../src/domain/entities/RefreshToken.js';

describe('RefreshToken', () => {
  describe('create', () => {
    it('should create a token with a future expiry', () => {
      const token = RefreshToken.create('user-123', 7 * 24 * 60 * 60 * 1000);

      expect(token.userId).toBe('user-123');
      expect(token.isRevoked).toBe(false);
      expect(token.expiresAt.getTime()).toBeGreaterThan(Date.now());
    });
  });

  describe('isExpired', () => {
    it('should return false for a fresh token', () => {
      const token = RefreshToken.create('user-123', 60000);
      expect(token.isExpired()).toBe(false);
    });

    it('should return true for an expired token', () => {
      const token = new RefreshToken({
        token: 'abc',
        userId: 'user-123',
        expiresAt: new Date(Date.now() - 1000)
      });
      expect(token.isExpired()).toBe(true);
    });
  });

  describe('isValid', () => {
    it('should return true for a non-expired, non-revoked token', () => {
      const token = RefreshToken.create('user-123', 60000);
      expect(token.isValid()).toBe(true);
    });

    it('should return false after revoke', () => {
      const token = RefreshToken.create('user-123', 60000);
      token.revoke();
      expect(token.isValid()).toBe(false);
    });
  });

  describe('revoke', () => {
    it('should mark the token as revoked', () => {
      const token = RefreshToken.create('user-123', 60000);
      token.revoke();
      expect(token.isRevoked).toBe(true);
    });

    it('should be idempotent', () => {
      const token = RefreshToken.create('user-123', 60000);
      token.revoke();
      token.revoke();
      expect(token.isRevoked).toBe(true);
    });
  });
});
