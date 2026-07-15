/**
 * Email value object unit tests.
 *
 * Verifies:
 * - Valid emails are accepted and normalized (lowercase, trimmed)
 * - Invalid emails throw InvalidEmailError
 * - Equality is structural
 */

import { describe, it, expect } from 'vitest';
import { Email } from '../../../src/domain/value-objects/Email.js';
import { InvalidEmailError } from '../../../src/domain/errors/InvalidEmailError.js';

describe('Email', () => {
  describe('create', () => {
    it('should create an Email from a valid address', () => {
      const email = Email.create('User@Example.COM');
      expect(email.value).toBe('user@example.com');
    });

    it('should trim whitespace', () => {
      const email = Email.create('  user@example.com  ');
      expect(email.value).toBe('user@example.com');
    });

    it('should throw InvalidEmailError for empty string', () => {
      expect(() => Email.create('')).toThrow(InvalidEmailError);
    });

    it('should throw InvalidEmailError for missing @', () => {
      expect(() => Email.create('userexample.com')).toThrow(InvalidEmailError);
    });

    it('should throw InvalidEmailError for missing domain', () => {
      expect(() => Email.create('user@')).toThrow(InvalidEmailError);
    });

    it('should throw InvalidEmailError for missing TLD', () => {
      expect(() => Email.create('user@example')).toThrow(InvalidEmailError);
    });
  });

  describe('equals', () => {
    it('should be equal to another Email with the same value', () => {
      const a = Email.create('user@example.com');
      const b = Email.create('USER@example.com');
      expect(a.equals(b)).toBe(true);
    });

    it('should not be equal to a different Email', () => {
      const a = Email.create('user@example.com');
      const b = Email.create('other@example.com');
      expect(a.equals(b)).toBe(false);
    });
  });
});
