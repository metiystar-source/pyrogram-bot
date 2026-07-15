/**
 * UserProfileDto.ts
 *
 * Output DTO for user profile endpoints.
 *
 * Purpose:
 * - Exposes only the fields that should be visible to clients
 * - Hides password hashes and other sensitive fields
 */

export interface UserProfileDto {
  readonly id: string;
  readonly email: string;
  readonly name: string;
  readonly role: string;
  readonly isActive: boolean;
  readonly createdAt: string;
  readonly updatedAt: string;
}
