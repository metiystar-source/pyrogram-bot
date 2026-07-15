/**
 * user.schema.ts
 *
 * Zod schemas for user endpoints.
 */

import { z } from 'zod';

export const updateUserRequestSchema = z.object({
  body: z
    .object({
      name: z
        .string()
        .min(1, 'Name cannot be empty')
        .max(100, 'Name is too long')
        .transform((s) => s.trim())
        .optional(),
      email: z
        .string()
        .email('Invalid email format')
        .max(254, 'Email is too long')
        .transform((s) => s.toLowerCase().trim())
        .optional()
    })
    .refine((data) => data.name !== undefined || data.email !== undefined, {
      message: 'At least one field (name or email) must be provided'
    })
});

export type UpdateUserRequestBody = z.infer<typeof updateUserRequestSchema>['body'];
