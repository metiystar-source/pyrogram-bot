/**
 * TokenResponseDto.ts
 *
 * Output DTO returned by auth use cases (login, register, refresh).
 *
 * Purpose:
 * - Standardizes the shape of token responses
 * - Prevents leaking internal fields (e.g. user.passwordHash)
 *
 * SOLID:
 * - Interface Segregation: dedicated output DTO
 */

export interface TokenResponseDto {
  readonly accessToken: string;
  readonly refreshToken: string;
  readonly expiresIn: number;
  readonly tokenType: 'Bearer';
}
