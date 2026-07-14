/**
 * UserId.ts
 *
 * Value Object representing a User identifier (UUID v4).
 *
 * Purpose:
 * - Type safety: prevents accidentally passing a PostId where a UserId is expected
 * - Validation: ensures the UUID is well-formed
 *
 * SOLID:
 * - Interface Segregation: dedicated type per aggregate identifier
 */

import { randomUUID } from 'node:crypto';
import { ValueObject } from './base/ValueObject.js';

const UUID_REGEX = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export interface UserIdProps {
  value: string;
}

export class UserId extends ValueObject<UserIdProps> {
  public get value(): string {
    return this.props.value;
  }

  private constructor(props: UserIdProps) {
    super(props);
  }

  /**
   * Generate a new random UserId.
   */
  public static generate(): UserId {
    return new UserId({ value: randomUUID() });
  }

  /**
   * Create from an existing UUID string.
   * @throws Error if the format is invalid.
   */
  public static create(value: string): UserId {
    if (!UUID_REGEX.test(value)) {
      throw new Error(`Invalid UserId format: "${value}"`);
    }
    return new UserId({ value: value.toLowerCase() });
  }
}
