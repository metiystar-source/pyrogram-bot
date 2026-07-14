/**
 * uuid.ts
 *
 * UUID generation utility.
 *
 * Purpose:
 * - Centralizes UUID generation so the underlying lib can be swapped
 * - Currently uses Node's built-in crypto.randomUUID (UUID v4)
 *
 * SOLID:
 * - Single Responsibility: only generates UUIDs
 */

import { randomUUID } from 'node:crypto';

export function generateUuid(): string {
  return randomUUID();
}
