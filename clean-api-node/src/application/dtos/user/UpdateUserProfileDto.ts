/**
 * UpdateUserProfileDto.ts
 *
 * Input DTO for the UpdateUserProfileUseCase.
 * All fields are optional: only provided fields will be updated.
 */

export interface UpdateUserProfileDto {
  readonly name?: string;
  readonly email?: string;
}
