/**
 * LoginUserDto.ts
 *
 * Input DTO for the LoginUserUseCase.
 */

export interface LoginUserDto {
  readonly email: string;
  readonly password: string;
}
