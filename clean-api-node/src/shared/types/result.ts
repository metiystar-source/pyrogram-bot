/**
 * result.ts
 *
 * Result<T, E> type for functional-style error handling.
 *
 * Purpose:
 * - Represents either a success (with value) or a failure (with error)
 * - Alternative to throwing exceptions for expected/operational errors
 * - Forces callers to handle both cases explicitly
 *
 * Usage:
 *   const result = await someOperation();
 *   if (result.isFailure) {
 *     return handleError(result.error);
 *   }
 *   return result.value;
 *
 * SOLID:
 * - Single Responsibility: only wraps success/failure
 */

export type Result<T, E = Error> =
  | { readonly isSuccess: true; readonly isFailure: false; readonly value: T }
  | { readonly isSuccess: false; readonly isFailure: true; readonly error: E };

export const Result = {
  success<T>(value: T): Result<T, never> {
    return { isSuccess: true, isFailure: false, value };
  },

  failure<E>(error: E): Result<never, E> {
    return { isSuccess: false, isFailure: true, error };
  }
};
