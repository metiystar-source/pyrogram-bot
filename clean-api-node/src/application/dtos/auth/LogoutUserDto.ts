/**
 * LogoutUserDto.ts
 *
 * Input DTO for the LogoutUserUseCase.
 */

export interface LogoutUserDto {
  readonly refreshToken: string;
}
