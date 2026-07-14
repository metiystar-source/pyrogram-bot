/**
 * UserAlreadyExistsError.ts
 *
 * Thrown when attempting to register a user with an email that already exists.
 */

import { DomainError } from './DomainError.js';

export class UserAlreadyExistsError extends DomainError {
  constructor(email: string) {
    super(`User with email "${email}" already exists`, 409, 'USER_ALREADY_EXISTS');
  }
}
