/**
 * JwtTokenService.ts
 *
 * Implementation of ITokenService using the `jsonwebtoken` library.
 *
 * Purpose:
 * - Generates and verifies JWT access tokens (HS256)
 * - Generates opaque refresh tokens (also JWT-based, but longer-lived)
 * - Reads secrets and TTLs from application config
 *
 * SOLID:
 * - Dependency Inversion: implements the application port ITokenService
 * - Single Responsibility: only handles JWT operations
 *
 * Security:
 * - Access tokens are short-lived (15m default)
 * - Refresh tokens are long-lived (7d default) and must be stored in DB
 * - Secrets are read from env (min 32 chars)
 */

import jwt from 'jsonwebtoken';
import { ITokenService, TokenPayload } from '../../application/ports/ITokenService.js';
import { TokenInvalidError } from '../../domain/errors/TokenError.js';
import { getConfig } from '../config/config.js';

export class JwtTokenService implements ITokenService {
  private readonly accessSecret: string;
  private readonly refreshSecret: string;
  private readonly accessExpiresIn: string;
  private readonly refreshExpiresIn: string;
  private readonly accessTtlSeconds: number;
  private readonly refreshTtlMs: number;

  constructor() {
    const config = getConfig();
    this.accessSecret = config.jwt.accessSecret;
    this.refreshSecret = config.jwt.refreshSecret;
    this.accessExpiresIn = config.jwt.accessExpiresIn;
    this.refreshExpiresIn = config.jwt.refreshExpiresIn;
    this.accessTtlSeconds = config.jwt.accessTtlSeconds;
    this.refreshTtlMs = config.jwt.refreshTtlMs;
  }

  async generateAccessToken(payload: TokenPayload): Promise<string> {
    return new Promise((resolve, reject) => {
      jwt.sign(
        { ...payload, type: 'access' },
        this.accessSecret,
        { expiresIn: this.accessExpiresIn as jwt.SignOptions['expiresIn'] },
        (err, token) => {
          if (err || !token) {
            reject(err ?? new Error('Failed to generate access token'));
            return;
          }
          resolve(token);
        }
      );
    });
  }

  async generateRefreshToken(payload: TokenPayload): Promise<string> {
    return new Promise((resolve, reject) => {
      jwt.sign(
        { ...payload, type: 'refresh' },
        this.refreshSecret,
        { expiresIn: this.refreshExpiresIn as jwt.SignOptions['expiresIn'] },
        (err, token) => {
          if (err || !token) {
            reject(err ?? new Error('Failed to generate refresh token'));
            return;
          }
          resolve(token);
        }
      );
    });
  }

  async verifyAccessToken(token: string): Promise<TokenPayload> {
    return new Promise((resolve, reject) => {
      jwt.verify(token, this.accessSecret, (err, decoded) => {
        if (err) {
          reject(new TokenInvalidError());
          return;
        }
        const payload = decoded as jwt.JwtPayload;
        if (payload.type !== 'access') {
          reject(new TokenInvalidError());
          return;
        }
        resolve({
          userId: payload.userId,
          email: payload.email,
          role: payload.role
        });
      });
    });
  }

  async decodeRefreshToken(token: string): Promise<TokenPayload | null> {
    return new Promise((resolve) => {
      jwt.verify(token, this.refreshSecret, (err, decoded) => {
        if (err || !decoded) {
          resolve(null);
          return;
        }
        const payload = decoded as jwt.JwtPayload;
        if (payload.type !== 'refresh') {
          resolve(null);
          return;
        }
        resolve({
          userId: payload.userId,
          email: payload.email,
          role: payload.role
        });
      });
    });
  }

  getAccessTokenTtlSeconds(): number {
    return this.accessTtlSeconds;
  }

  getRefreshTokenTtlMs(): number {
    return this.refreshTtlMs;
  }
}
