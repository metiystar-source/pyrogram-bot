/**
 * InvalidPasswordError.ts
 *
 * Thrown when a password does not meet complexity requirements.
 */

import { DomainError } from './DomainError.js';

export class InvalidPasswordError extends DomainError {
  constructor(reason: string) {
    super(`Invalid password: ${reason}`, 400, 'INVALID_PASSWORD');
  }
}
