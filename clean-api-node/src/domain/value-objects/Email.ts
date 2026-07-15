/**
 * Email.ts
 *
 * Value Object representing a validated email address.
 *
 * Rules:
 * - Must match a standard email format
 * - Is case-insensitive (normalized to lowercase)
 * - Is trimmed
 * - Throws InvalidEmailError on invalid input
 *
 * SOLID:
 * - Single Responsibility: only validates and stores an email
 */

import { ValueObject } from './base/ValueObject.js';
import { InvalidEmailError } from '../errors/InvalidEmailError.js';

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export interface EmailProps {
  value: string;
}

export class Email extends ValueObject<EmailProps> {
  public get value(): string {
    return this.props.value;
  }

  private constructor(props: EmailProps) {
    super(props);
  }

  /**
   * Factory method. Validates and normalizes input.
   */
  public static create(raw: string): Email {
    if (!raw || typeof raw !== 'string') {
      throw new InvalidEmailError(String(raw));
    }

    const trimmed = raw.trim().toLowerCase();

    if (!EMAIL_REGEX.test(trimmed)) {
      throw new InvalidEmailError(raw);
    }

    if (trimmed.length > 254) {
      throw new InvalidEmailError(raw);
    }

    return new Email({ value: trimmed });
  }

  /**
   * Reconstruct from persistence (assumed valid).
   */
  public static fromPersistent(value: string): Email {
    return new Email({ value });
  }
}
