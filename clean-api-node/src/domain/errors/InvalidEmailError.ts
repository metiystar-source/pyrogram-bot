/**
 * InvalidEmailError.ts
 *
 * Thrown when an Email value object is constructed with an invalid format.
 */

import { DomainError } from './DomainError.js';

export class InvalidEmailError extends DomainError {
  constructor(email: string) {
    super(`Invalid email format: "${email}"`, 400, 'INVALID_EMAIL');
  }
}
