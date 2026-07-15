/**
 * RegisterUserDto.ts
 *
 * Input DTO for the RegisterUserUseCase.
 *
 * Purpose:
 * - Carries data from the interface layer (HTTP controller) to the application layer
 * - Is HTTP-agnostic: the same DTO can come from a CLI, gRPC, or test
 * - Is a plain object type (no methods), to keep serialization trivial
 *
 * SOLID:
 * - Interface Segregation: separate DTO per use case
 *
 * Validation is performed by Zod schemas in the interface layer (schemas/).
 */

export interface RegisterUserDto {
  readonly email: string;
  readonly password: string;
  readonly name: string;
}
