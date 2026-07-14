/**
 * auth.schema.ts
 *
 * Zod schemas for auth endpoints (request validation).
 *
 * Purpose:
 * - Declarative input validation at the HTTP boundary
 * - Used by the validate middleware
 * - Reused by OpenAPI documentation generators
 *
 * SOLID:
 * - Single Responsibility: only validates request shape
 */

import { z } from 'zod';

export const registerRequestSchema = z.object({
  body: z.object({
    email: z
      .string()
      .min(1, 'Email is required')
      .email('Invalid email format')
      .max(254, 'Email is too long')
      .transform((s) => s.toLowerCase().trim()),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters')
      .max(128, 'Password is too long')
      .regex(/[a-zA-Z]/, 'Password must contain at least one letter')
      .regex(/\d/, 'Password must contain at least one digit'),
    name: z
      .string()
      .min(1, 'Name is required')
      .max(100, 'Name is too long')
      .transform((s) => s.trim())
  })
});

export const loginRequestSchema = z.object({
  body: z.object({
    email: z
      .string()
      .min(1, 'Email is required')
      .email('Invalid email format')
      .transform((s) => s.toLowerCase().trim()),
    password: z.string().min(1, 'Password is required')
  })
});

export const refreshTokenRequestSchema = z.object({
  body: z.object({
    refreshToken: z.string().min(1, 'Refresh token is required')
  })
});

export const logoutRequestSchema = z.object({
  body: z.object({
    refreshToken: z.string().min(1, 'Refresh token is required')
  })
});

export type RegisterRequestBody = z.infer<typeof registerRequestSchema>['body'];
export type LoginRequestBody = z.infer<typeof loginRequestSchema>['body'];
export type RefreshTokenRequestBody = z.infer<typeof refreshTokenRequestSchema>['body'];
export type LogoutRequestBody = z.infer<typeof logoutRequestSchema>['body'];
