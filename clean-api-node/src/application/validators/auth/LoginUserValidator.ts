/**
 * LoginUserValidator.ts
 *
 * Application-level validator for the LoginUserDto.
 */

import { z } from 'zod';

const LoginUserSchema = z.object({
  email: z.string().min(1, 'Email is required').email('Invalid email format'),
  password: z.string().min(1, 'Password is required')
});

export class LoginUserValidator {
  validate(input: unknown): z.infer<typeof LoginUserSchema> {
    return LoginUserSchema.parse(input);
  }

  safeValidate(input: unknown) {
    return LoginUserSchema.safeParse(input);
  }
}

export { LoginUserSchema };
