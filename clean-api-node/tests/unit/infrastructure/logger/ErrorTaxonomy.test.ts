/**
 * ErrorTaxonomy unit tests.
 *
 * Verifies that errors are correctly classified into categories
 * with appropriate log levels, HTTP statuses, and error codes.
 */

import { describe, it, expect } from 'vitest';
import { z, ZodError } from 'zod';
import { classifyError } from '../../../../src/infrastructure/logger/ErrorTaxonomy.js';
import { DomainError } from '../../../../src/domain/errors/DomainError.js';
import { InvalidCredentialsError } from '../../../../src/domain/errors/InvalidCredentialsError.js';
import { UserAlreadyExistsError } from '../../../../src/domain/errors/UserAlreadyExistsError.js';
import { UserNotFoundError } from '../../../../src/domain/errors/UserNotFoundError.js';

describe('ErrorTaxonomy.classifyError', () => {
  describe('Domain errors', () => {
    it('should classify InvalidCredentialsError as domain', () => {
      const error = new InvalidCredentialsError();
      const result = classifyError(error);

      expect(result.errorClass).toBe('domain');
      expect(result.httpStatus).toBe(401);
      expect(result.errorCode).toBe('INVALID_CREDENTIALS');
      expect(result.isOperational).toBe(true);
      expect(result.shouldExposeDetails).toBe(true);
      expect(result.logLevel).toBe('warn');
    });

    it('should classify UserAlreadyExistsError as domain with 409', () => {
      const error = new UserAlreadyExistsError('user@example.com');
      const result = classifyError(error);

      expect(result.errorClass).toBe('domain');
      expect(result.httpStatus).toBe(409);
      expect(result.errorCode).toBe('USER_ALREADY_EXISTS');
    });

    it('should classify UserNotFoundError as domain with 404', () => {
      const error = new UserNotFoundError('user-123');
      const result = classifyError(error);

      expect(result.errorClass).toBe('domain');
      expect(result.httpStatus).toBe(404);
      expect(result.errorCode).toBe('USER_NOT_FOUND');
    });

    it('should classify custom DomainError subclasses', () => {
      class CustomDomainError extends DomainError {
        constructor() {
          super('Custom error', 418, 'CUSTOM_ERROR');
        }
      }

      const result = classifyError(new CustomDomainError());
      expect(result.errorClass).toBe('domain');
      expect(result.httpStatus).toBe(418);
      expect(result.errorCode).toBe('CUSTOM_ERROR');
    });
  });

  describe('Validation errors', () => {
    it('should classify ZodError as validation', () => {
      try {
        // Trigger a real ZodError
        const schema = z.object({ email: z.string().email() });
        schema.parse({ email: 'not-an-email' });
        expect.fail('Should have thrown');
      } catch (error) {
        expect(error).toBeInstanceOf(ZodError);
        const result = classifyError(error);
        expect(result.errorClass).toBe('validation');
        expect(result.httpStatus).toBe(400);
        expect(result.errorCode).toBe('VALIDATION_ERROR');
        expect(result.logLevel).toBe('warn');
      }
    });
  });

  describe('Programming errors', () => {
    it('should classify TypeError as programming error', () => {
      const error = new TypeError('Cannot read properties of undefined');
      const result = classifyError(error);

      expect(result.errorClass).toBe('programming');
      expect(result.httpStatus).toBe(500);
      expect(result.errorCode).toBe('TYPE_ERROR');
      expect(result.isOperational).toBe(false);
      expect(result.shouldExposeDetails).toBe(false);
      expect(result.logLevel).toBe('error');
    });

    it('should classify RangeError as programming error', () => {
      const error = new RangeError('Invalid array length');
      const result = classifyError(error);

      expect(result.errorClass).toBe('programming');
      expect(result.errorCode).toBe('RANGE_ERROR');
    });

    it('should classify ReferenceError as programming error', () => {
      const error = new ReferenceError('x is not defined');
      const result = classifyError(error);

      expect(result.errorClass).toBe('programming');
      expect(result.errorCode).toBe('REFERENCE_ERROR');
    });

    it('should classify SyntaxError as programming error', () => {
      const error = new SyntaxError('Unexpected token');
      const result = classifyError(error);

      expect(result.errorClass).toBe('programming');
      expect(result.errorCode).toBe('SYNTAX_ERROR');
    });
  });

  describe('Database errors', () => {
    it('should classify PrismaClientKnownRequestError as database', () => {
      const error = new Error('Record not found');
      error.name = 'PrismaClientKnownRequestError';

      const result = classifyError(error);

      expect(result.errorClass).toBe('database');
      expect(result.httpStatus).toBe(500);
      expect(result.errorCode).toBe('DATABASE_ERROR');
      expect(result.isOperational).toBe(true);
    });

    it('should classify PrismaClientValidationError as validation', () => {
      const error = new Error('Missing required field');
      error.name = 'PrismaClientValidationError';

      const result = classifyError(error);

      expect(result.errorClass).toBe('validation');
      expect(result.httpStatus).toBe(400);
    });

    it('should classify PrismaClientInitializationError as fatal database', () => {
      const error = new Error('Cannot connect to database');
      error.name = 'PrismaClientInitializationError';

      const result = classifyError(error);

      expect(result.errorClass).toBe('database');
      expect(result.logLevel).toBe('fatal');
      expect(result.httpStatus).toBe(503);
    });
  });

  describe('Network errors', () => {
    it('should classify ECONNREFUSED as network error', () => {
      const error = new Error('connect ECONNREFUSED 127.0.0.1:5432');
      const result = classifyError(error);

      expect(result.errorClass).toBe('network');
      expect(result.httpStatus).toBe(502);
      expect(result.errorCode).toBe('NETWORK_ERROR');
    });

    it('should classify ETIMEDOUT as network error', () => {
      const error = new Error('ETIMEDOUT');
      const result = classifyError(error);

      expect(result.errorClass).toBe('network');
    });

    it('should classify ENOTFOUND as network error', () => {
      const error = new Error('getaddrinfo ENOTFOUND db.example.com');
      const result = classifyError(error);

      expect(result.errorClass).toBe('network');
    });
  });

  describe('Unknown errors', () => {
    it('should classify plain Error as unknown', () => {
      const result = classifyError(new Error('Something happened'));

      expect(result.errorClass).toBe('unknown');
      expect(result.httpStatus).toBe(500);
      expect(result.errorCode).toBe('INTERNAL_ERROR');
      expect(result.isOperational).toBe(false);
      expect(result.shouldExposeDetails).toBe(false);
      expect(result.logLevel).toBe('error');
    });

    it('should classify non-Error values as unknown', () => {
      const result = classifyError('just a string');

      expect(result.errorClass).toBe('unknown');
      expect(result.errorCode).toBe('INTERNAL_ERROR');
    });

    it('should classify null as unknown', () => {
      const result = classifyError(null);

      expect(result.errorClass).toBe('unknown');
    });

    it('should classify undefined as unknown', () => {
      const result = classifyError(undefined);

      expect(result.errorClass).toBe('unknown');
    });
  });
});
