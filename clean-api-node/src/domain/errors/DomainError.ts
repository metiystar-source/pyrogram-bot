/**
 * DomainError.ts
 *
 * Base class for all domain-level errors.
 * Domain errors represent business rule violations (e.g. invalid email,
 * user already exists). They are thrown by entities and use cases, then
 * caught and translated to HTTP responses by the error middleware.
 *
 * SOLID:
 * - Single Responsibility: only provides domain error structure
 * - Open/Closed: new error types extend this base without modifying it
 */

export abstract class DomainError extends Error {
  public readonly statusCode: number;
  public readonly code: string;
  public readonly isOperational: boolean;

  protected constructor(message: string, statusCode: number, code: string) {
    super(message);
    this.name = this.constructor.name;
    this.statusCode = statusCode;
    this.code = code;
    this.isOperational = true;

    // Maintain proper stack trace (V8 engines)
    if (Error.captureStackTrace) {
      Error.captureStackTrace(this, this.constructor);
    }
  }
}
