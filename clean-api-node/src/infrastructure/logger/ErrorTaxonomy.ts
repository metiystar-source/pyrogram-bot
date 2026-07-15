/**
 * ErrorTaxonomy.ts
 *
 * Classifies errors into categories for consistent logging and HTTP responses.
 *
 * Purpose:
 * - Provides a unified classification of all error types in the system
 * - Maps each error type to a log level, HTTP status, and error code
 * - Avoids repetitive if-else chains in error middleware
 *
 * SOLID:
 * - Open/Closed: new error types can be added without modifying the classifier
 * - Single Responsibility: only classifies errors
 */

import { DomainError } from '../../domain/errors/DomainError.js';
import { ZodError } from 'zod';

export type ErrorClass =
  | 'domain' // Business rule violation (expected, operational)
  | 'validation' // Input validation failure (expected, operational)
  | 'authentication' // Auth failure (expected, operational)
  | 'authorization' // Permission denied (expected, operational)
  | 'not_found' // Resource not found (expected, operational)
  | 'rate_limit' // Rate limit exceeded (expected, operational)
  | 'database' // Database error (unexpected, may be operational)
  | 'network' // Network/external service error (unexpected)
  | 'configuration' // Config error (fatal at startup)
  | 'programming' // Bug in the code (unexpected, programming error)
  | 'unknown'; // Unclassified

export type LogLevel = 'trace' | 'debug' | 'info' | 'warn' | 'error' | 'fatal';

export interface ErrorClassification {
  errorClass: ErrorClass;
  logLevel: LogLevel;
  httpStatus: number;
  errorCode: string;
  isOperational: boolean;
  shouldExposeDetails: boolean;
}

// ============================================
// Classifier
// ============================================

/**
 * Classify an error based on its type and properties.
 */
export function classifyError(error: unknown): ErrorClassification {
  // 1. Domain errors (already have statusCode and code)
  if (error instanceof DomainError) {
    return {
      errorClass: 'domain',
      logLevel: 'warn',
      httpStatus: error.statusCode,
      errorCode: error.code,
      isOperational: true,
      shouldExposeDetails: true
    };
  }

  // 2. Zod validation errors
  if (error instanceof ZodError) {
    return {
      errorClass: 'validation',
      logLevel: 'warn',
      httpStatus: 400,
      errorCode: 'VALIDATION_ERROR',
      isOperational: true,
      shouldExposeDetails: true
    };
  }

  // 3. Built-in error types
  if (error instanceof TypeError) {
    return {
      errorClass: 'programming',
      logLevel: 'error',
      httpStatus: 500,
      errorCode: 'TYPE_ERROR',
      isOperational: false,
      shouldExposeDetails: false
    };
  }

  if (error instanceof RangeError) {
    return {
      errorClass: 'programming',
      logLevel: 'error',
      httpStatus: 500,
      errorCode: 'RANGE_ERROR',
      isOperational: false,
      shouldExposeDetails: false
    };
  }

  if (error instanceof ReferenceError) {
    return {
      errorClass: 'programming',
      logLevel: 'error',
      httpStatus: 500,
      errorCode: 'REFERENCE_ERROR',
      isOperational: false,
      shouldExposeDetails: false
    };
  }

  if (error instanceof SyntaxError) {
    return {
      errorClass: 'programming',
      logLevel: 'error',
      httpStatus: 500,
      errorCode: 'SYNTAX_ERROR',
      isOperational: false,
      shouldExposeDetails: false
    };
  }

  // 4. Prisma errors (by name, to avoid importing @prisma/client here)
  if (error instanceof Error) {
    const name = error.name;
    if (name === 'PrismaClientKnownRequestError') {
      return {
        errorClass: 'database',
        logLevel: 'error',
        httpStatus: 500,
        errorCode: 'DATABASE_ERROR',
        isOperational: true,
        shouldExposeDetails: false
      };
    }
    if (name === 'PrismaClientValidationError') {
      return {
        errorClass: 'validation',
        logLevel: 'error',
        httpStatus: 400,
        errorCode: 'DATABASE_VALIDATION_ERROR',
        isOperational: true,
        shouldExposeDetails: false
      };
    }
    if (name === 'PrismaClientInitializationError') {
      return {
        errorClass: 'database',
        logLevel: 'fatal',
        httpStatus: 503,
        errorCode: 'DATABASE_UNAVAILABLE',
        isOperational: true,
        shouldExposeDetails: false
      };
    }

    // 5. Network errors (by message pattern)
    const message = error.message.toLowerCase();
    if (
      message.includes('econnrefused') ||
      message.includes('econnreset') ||
      message.includes('etimedout') ||
      message.includes('enotfound')
    ) {
      return {
        errorClass: 'network',
        logLevel: 'error',
        httpStatus: 502,
        errorCode: 'NETWORK_ERROR',
        isOperational: true,
        shouldExposeDetails: false
      };
    }
  }

  // 6. Unknown errors
  return {
    errorClass: 'unknown',
    logLevel: 'error',
    httpStatus: 500,
    errorCode: 'INTERNAL_ERROR',
    isOperational: false,
    shouldExposeDetails: false
  };
}
