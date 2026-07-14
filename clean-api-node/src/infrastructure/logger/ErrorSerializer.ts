/**
 * ErrorSerializer.ts
 *
 * Serializes Error objects into structured log metadata.
 *
 * Purpose:
 * - Extracts useful information from Error objects (name, message, stack, cause)
 * - Handles circular references safely
 * - Preserves the cause chain (Error.cause, introduced in ES2022)
 * - Includes custom error properties (e.g. DomainError.code, statusCode)
 *
 * SOLID:
 * - Single Responsibility: only serializes errors for logging
 */

export interface SerializedError {
  /** Error class name (e.g. "TypeError", "DomainError") */
  name: string;

  /** Error message */
  message: string;

  /** Stack trace (if available) */
  stack?: string[];

  /** Cause chain (if the error has a cause) */
  cause?: SerializedError;

  /** Custom properties from the error object */
  properties?: Record<string, unknown>;
}

/**
 * Serialize an Error into a structured object suitable for logging.
 *
 * @param error - The error to serialize (can be unknown)
 * @param maxDepth - Maximum cause chain depth (default: 5)
 * @returns Serialized error object
 */
export function serializeError(
  error: unknown,
  maxDepth: number = 5
): SerializedError {
  return serializeErrorInternal(error, maxDepth, 0, new WeakSet<object>());
}

function serializeErrorInternal(
  error: unknown,
  maxDepth: number,
  currentDepth: number,
  seen: WeakSet<object>
): SerializedError {
  // Handle non-Error values
  if (error === null || error === undefined) {
    return {
      name: typeof error,
      message: String(error)
    };
  }

  if (typeof error !== 'object') {
    return {
      name: typeof error,
      message: String(error)
    };
  }

  // Avoid circular references
  if (seen.has(error as object)) {
    return {
      name: 'CircularReference',
      message: '[Circular reference detected]'
    };
  }
  seen.add(error as object);

  const err = error as Record<string, unknown>;
  const name = typeof err.name === 'string' ? err.name : 'UnknownError';
  const message = typeof err.message === 'string' ? err.message : String(error);

  // Parse stack trace into an array of lines
  const stack = typeof err.stack === 'string' ? parseStack(err.stack) : undefined;

  // Serialize the cause chain (if present and depth allows)
  let cause: SerializedError | undefined;
  if (currentDepth < maxDepth && err.cause !== undefined) {
    cause = serializeErrorInternal(err.cause, maxDepth, currentDepth + 1, seen);
  }

  // Extract custom properties (excluding standard Error fields)
  const standardFields = new Set(['name', 'message', 'stack', 'cause']);
  const properties: Record<string, unknown> = {};
  let hasProperties = false;

  for (const key of Object.keys(err)) {
    if (!standardFields.has(key)) {
      try {
        properties[key] = safeSerialize(err[key], seen);
        hasProperties = true;
      } catch {
        // Skip properties that throw on access
      }
    }
  }

  return {
    name,
    message,
    stack,
    cause,
    ...(hasProperties ? { properties } : {})
  };
}

/**
 * Parse a stack trace string into an array of trimmed lines.
 */
function parseStack(stack: string): string[] {
  return stack
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.length > 0);
}

/**
 * Safely serialize any value, handling circular references.
 */
function safeSerialize(value: unknown, seen: WeakSet<object>): unknown {
  if (value === null || typeof value !== 'object') {
    return value;
  }

  if (seen.has(value as object)) {
    return '[Circular]';
  }
  seen.add(value as object);

  if (Array.isArray(value)) {
    return value.slice(0, 10).map((v) => safeSerialize(v, seen));
  }

  const result: Record<string, unknown> = {};
  for (const key of Object.keys(value as Record<string, unknown>).slice(0, 20)) {
    try {
      result[key] = safeSerialize((value as Record<string, unknown>)[key], seen);
    } catch {
      result[key] = '[Error accessing property]';
    }
  }
  return result;
}
