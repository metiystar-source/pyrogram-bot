/**
 * IPasswordHasher.ts
 *
 * Application port for password hashing.
 *
 * This is a re-export of the domain's IPasswordHashingService for
 * convenience from the application layer. The canonical definition
 * lives in the domain layer (domain/services/PasswordHashingService.ts)
 * because password hashing is considered a domain rule.
 *
 * Keeping this re-export here means use cases can import all their
 * dependencies from `@application/ports` without reaching into domain.
 */

export { type IPasswordHashingService as IPasswordHasher } from '../../domain/services/PasswordHashingService.js';
