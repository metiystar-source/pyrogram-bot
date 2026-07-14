/**
 * ErrorSerializer unit tests.
 *
 * Verifies that errors are correctly serialized into structured objects,
 * including cause chains, custom properties, and circular reference handling.
 */

import { describe, it, expect } from 'vitest';
import { serializeError } from '../../../../src/infrastructure/logger/ErrorSerializer.js';

describe('ErrorSerializer', () => {
  describe('serializeError', () => {
    it('should serialize a basic Error', () => {
      const error = new Error('Something went wrong');

      const serialized = serializeError(error);

      expect(serialized.name).toBe('Error');
      expect(serialized.message).toBe('Something went wrong');
      expect(serialized.stack).toBeDefined();
      expect(Array.isArray(serialized.stack)).toBe(true);
      expect(serialized.stack!.length).toBeGreaterThan(0);
    });

    it('should serialize a TypeError with its specific name', () => {
      const error = new TypeError('Cannot read properties of undefined');

      const serialized = serializeError(error);

      expect(serialized.name).toBe('TypeError');
      expect(serialized.message).toBe('Cannot read properties of undefined');
    });

    it('should serialize custom error properties', () => {
      class CustomError extends Error {
        constructor(
          message: string,
          public readonly code: string,
          public readonly statusCode: number
        ) {
          super(message);
          this.name = 'CustomError';
        }
      }

      const error = new CustomError('Not found', 'NOT_FOUND', 404);
      const serialized = serializeError(error);

      expect(serialized.name).toBe('CustomError');
      expect(serialized.message).toBe('Not found');
      expect(serialized.properties).toBeDefined();
      expect(serialized.properties!.code).toBe('NOT_FOUND');
      expect(serialized.properties!.statusCode).toBe(404);
    });

    it('should serialize the cause chain', () => {
      const rootCause = new Error('Database connection failed');
      const middleError = new Error('Failed to load user', { cause: rootCause });
      const topError = new Error('Request failed', { cause: middleError });

      const serialized = serializeError(topError);

      expect(serialized.message).toBe('Request failed');
      expect(serialized.cause).toBeDefined();
      expect(serialized.cause!.message).toBe('Failed to load user');
      expect(serialized.cause!.cause).toBeDefined();
      expect(serialized.cause!.cause!.message).toBe('Database connection failed');
    });

    it('should respect maxDepth for cause chains', () => {
      const rootCause = new Error('Level 4');
      const level3 = new Error('Level 3', { cause: rootCause });
      const level2 = new Error('Level 2', { cause: level3 });
      const level1 = new Error('Level 1', { cause: level2 });

      const serialized = serializeError(level1, 2);

      expect(serialized.message).toBe('Level 1');
      expect(serialized.cause).toBeDefined();
      expect(serialized.cause!.message).toBe('Level 2');
      expect(serialized.cause!.cause).toBeDefined();
      expect(serialized.cause!.cause!.message).toBe('Level 3');
      // Level 4 should not be serialized (maxDepth=2)
      expect(serialized.cause!.cause!.cause).toBeUndefined();
    });

    it('should handle circular references', () => {
      const error: Record<string, unknown> = { name: 'CircularError', message: 'Circular' };
      error.self = error;

      const serialized = serializeError(error);

      expect(serialized.name).toBe('CircularError');
      expect(serialized.message).toBe('Circular');
      expect(serialized.properties).toBeDefined();
      expect(serialized.properties!.self).toBe('[Circular]');
    });

    it('should handle non-Error values', () => {
      expect(serializeError('string error').message).toBe('string error');
      expect(serializeError(42).message).toBe('42');
      expect(serializeError(null).message).toBe('null');
      expect(serializeError(undefined).message).toBe('undefined');
    });

    it('should parse stack trace into an array', () => {
      const error = new Error('Test');
      // Force a known stack format
      error.stack = 'Error: Test\n    at line1\n    at line2\n    at line3';

      const serialized = serializeError(error);

      expect(serialized.stack).toEqual(['Error: Test', 'at line1', 'at line2', 'at line3']);
    });

    it('should handle errors with non-string stack', () => {
      const error: Record<string, unknown> = {
        name: 'WeirdError',
        message: 'Weird',
        stack: 12345
      };

      const serialized = serializeError(error);

      expect(serialized.stack).toBeUndefined();
    });
  });
});
