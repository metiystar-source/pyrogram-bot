/**
 * ITokenService.ts
 *
 * Application port for JWT token operations.
 *
 * Why is this in application layer (not domain)?
 * - JWT is an application/infrastructure concern, not a business rule
 * - The domain only cares about authentication state (active/inactive)
 * - The application layer needs to issue/verify tokens for use cases
 *
 * SOLID:
 * - Dependency Inversion: application defines, infrastructure implements
 * - Open/Closed: swap HS256 → RS256 without touching use cases
 */

export interface TokenPayload {
  readonly userId: string;
  readonly email: string;
  readonly role: string;
}

export interface ITokenService {
  /**
   * Generate a short-lived access token.
   */
  generateAccessToken(payload: TokenPayload): Promise<string>;

  /**
   * Generate a long-lived refresh token (opaque string, not JWT).
   */
  generateRefreshToken(payload: TokenPayload): Promise<string>;

  /**
   * Verify an access token. Returns the decoded payload.
   * @throws if the token is invalid or expired.
   */
  verifyAccessToken(token: string): Promise<TokenPayload>;

  /**
   * Decode a refresh token's payload (without strict verification).
   * Used to inspect the token before checking it against the repository.
   */
  decodeRefreshToken(token: string): Promise<TokenPayload | null>;

  /**
   * Returns the access token TTL in seconds.
   */
  getAccessTokenTtlSeconds(): number;

  /**
   * Returns the refresh token TTL in milliseconds.
   */
  getRefreshTokenTtlMs(): number;
}
