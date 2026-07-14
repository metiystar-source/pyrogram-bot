/**
 * Password.ts
 *
 * Value Object representing a password.
 *
 * Two construction modes:
 * - Password.create(plain): for user input — validates complexity, stores as plain
 *   (to be hashed by IPasswordHasher in application layer)
 * - Password.fromHash(hashed): for loading from DB — wraps existing hash
 *
 * Rules:
 * - Min length 8, max length 128
 * - At least one letter and one digit (configurable)
 * - NEVER stores plain passwords after hashing
 *
 * SOLID:
 * - Single Responsibility: validates and wraps password
 * - Open/Closed: complexity rules can be extended without breaking callers
 */

import { ValueObject } from './base/ValueObject.js';
import { InvalidPasswordError } from '../errors/InvalidPasswordError.js';

const MIN_LENGTH = 8;
const MAX_LENGTH = 128;

export interface PasswordProps {
  value: string;
  isHashed: boolean;
}

export class Password extends ValueObject<PasswordProps> {
  public get value(): string {
    return this.props.value;
  }

  public get isHashed(): boolean {
    return this.props.isHashed;
  }

  private constructor(props: PasswordProps) {
    super(props);
  }

  /**
   * Create from user input (plain text). Validates complexity.
   * The value should be hashed before persistence.
   */
  public static create(plain: string): Password {
    Password.validateComplexity(plain);
    return new Password({ value: plain, isHashed: false });
  }

  /**
   * Create from an existing hash (loaded from DB).
   */
  public static fromHash(hashed: string): Password {
    return new Password({ value: hashed, isHashed: true });
  }

  /**
   * Validate password complexity rules.
   * @throws InvalidPasswordError
   */
  private static validateComplexity(plain: string): void {
    if (!plain || typeof plain !== 'string') {
      throw new InvalidPasswordError('password is required');
    }

    if (plain.length < MIN_LENGTH) {
      throw new InvalidPasswordError(`must be at least ${MIN_LENGTH} characters long`);
    }

    if (plain.length > MAX_LENGTH) {
      throw new InvalidPasswordError(`must not exceed ${MAX_LENGTH} characters`);
    }

    if (!/[a-zA-Z]/.test(plain)) {
      throw new InvalidPasswordError('must contain at least one letter');
    }

    if (!/\d/.test(plain)) {
      throw new InvalidPasswordError('must contain at least one digit');
    }
  }
}
