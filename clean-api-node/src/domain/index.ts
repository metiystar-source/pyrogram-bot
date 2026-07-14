/**
 * Barrel file for the domain layer.
 * Re-exports all public domain entities, value objects, events, and contracts.
 *
 * Importing from outside the domain layer should go through this file:
 *   import { User, Email, IUserRepository } from '@domain/index.js';
 */

// Entities
export { Entity } from './entities/base/Entity.js';
export { User, type UserRole, type UserProps } from './entities/User.js';
export { RefreshToken, type RefreshTokenProps } from './entities/RefreshToken.js';

// Value Objects
export { ValueObject } from './value-objects/base/ValueObject.js';
export { Email } from './value-objects/Email.js';
export { Password } from './value-objects/Password.js';
export { UserId } from './value-objects/UserId.js';

// Events
export { type DomainEvent } from './events/base/DomainEvent.js';
export { UserRegistered } from './events/UserRegistered.js';
export { UserLoggedIn } from './events/UserLoggedIn.js';

// Repositories (contracts)
export { type IUserRepository } from './repositories/IUserRepository.js';
export { type IRefreshTokenRepository } from './repositories/IRefreshTokenRepository.js';

// Domain Services (contracts)
export { type IPasswordHashingService } from './services/PasswordHashingService.js';

// Errors
export { DomainError } from './errors/DomainError.js';
export { InvalidEmailError } from './errors/InvalidEmailError.js';
export { UserAlreadyExistsError } from './errors/UserAlreadyExistsError.js';
export { UserNotFoundError } from './errors/UserNotFoundError.js';
export { InvalidCredentialsError } from './errors/InvalidCredentialsError.js';
export { InvalidPasswordError } from './errors/InvalidPasswordError.js';
export { TokenExpiredError, TokenInvalidError, TokenRevokedError } from './errors/TokenError.js';
