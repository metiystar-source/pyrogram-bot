/**
 * TokenError.ts
 *
 * Base type for token-related domain errors (expired, invalid, revoked).
 */

import { DomainError } from './DomainError.js';

export class TokenExpiredError extends DomainError {
  constructor() {
    super('Token has expired', 401, 'TOKEN_EXPIRED');
  }
}

export class TokenInvalidError extends DomainError {
  constructor() {
    super('Token is invalid', 401, 'TOKEN_INVALID');
  }
}

export class TokenRevokedError extends DomainError {
  constructor() {
    super('Token has been revoked', 401, 'TOKEN_REVOKED');
  }
}
