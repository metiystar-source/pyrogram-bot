/**
 * RegisterUserValidator.ts
 *
 * Application-level validator for the RegisterUserDto.
 *
 * Purpose:
 * - Validates input at the application boundary (before reaching use case)
 * - Uses Zod for declarative, composable schema validation
 * - Returns parsed DTO or throws ZodError
 *
 * Note: Additional domain-level validation (Email VO, Password VO) happens
 * inside the use case. This validator handles HTTP input shape validation.
 *
 * SOLID:
 * - Single Responsibility: only validates the register DTO shape
 */

import { z } from 'zod';

const RegisterUserSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format')
    .max(254, 'Email is too long'),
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
});

export class RegisterUserValidator {
  validate(input: unknown): z.infer<typeof RegisterUserSchema> {
    return RegisterUserSchema.parse(input);
  }

  safeValidate(input: unknown) {
    return RegisterUserSchema.safeParse(input);
  }
}

export { RegisterUserSchema };
