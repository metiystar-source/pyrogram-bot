/**
 * UserNotFoundError.ts
 *
 * Thrown when a user lookup returns no result.
 */

import { DomainError } from './DomainError.js';

export class UserNotFoundError extends DomainError {
  constructor(identifier: string) {
    super(`User not found: "${identifier}"`, 404, 'USER_NOT_FOUND');
  }
}
