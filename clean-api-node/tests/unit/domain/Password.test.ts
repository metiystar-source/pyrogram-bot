/**
 * Password value object unit tests.
 *
 * Verifies:
 * - Password.create validates complexity
 * - Password.fromHash skips validation (assumed valid)
 * - isHashed flag is set correctly
 */

import { describe, it, expect } from 'vitest';
import { Password } from '../../../src/domain/value-objects/Password.js';
import { InvalidPasswordError } from '../../../src/domain/errors/InvalidPasswordError.js';

describe('Password', () => {
  describe('create', () => {
    it('should create a Password from a valid plain password', () => {
      const password = Password.create('ValidPass123');
      expect(password.value).toBe('ValidPass123');
      expect(password.isHashed).toBe(false);
    });

    it('should throw InvalidPasswordError for too short password', () => {
      expect(() => Password.create('Short1')).toThrow(InvalidPasswordError);
    });

    it('should throw InvalidPasswordError for missing letter', () => {
      expect(() => Password.create('12345678')).toThrow(InvalidPasswordError);
    });

    it('should throw InvalidPasswordError for missing digit', () => {
      expect(() => Password.create('abcdefgh')).toThrow(InvalidPasswordError);
    });

    it('should throw InvalidPasswordError for empty string', () => {
      expect(() => Password.create('')).toThrow(InvalidPasswordError);
    });
  });

  describe('fromHash', () => {
    it('should create a Password from an existing hash', () => {
      const password = Password.fromHash('$2b$12$somehashvalue');
      expect(password.value).toBe('$2b$12$somehashvalue');
      expect(password.isHashed).toBe(true);
    });
  });
});
