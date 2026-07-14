/**
 * InvalidCredentialsError.ts
 *
 * Thrown when authentication fails (wrong email or password).
 * Uses a generic message to avoid leaking which field was incorrect.
 */

import { DomainError } from './DomainError.js';

export class InvalidCredentialsError extends DomainError {
  constructor() {
    super('Invalid email or password', 401, 'INVALID_CREDENTIALS');
  }
}
