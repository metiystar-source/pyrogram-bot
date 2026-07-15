/**
 * PasswordHashingService.ts
 *
 * Domain-level contract for password hashing.
 *
 * Why an interface in the domain layer?
 * - The domain needs to hash passwords (business rule)
 * - But the algorithm (bcrypt, argon2, scrypt) is an infrastructure concern
 * - So we define the contract here, and infrastructure implements it
 *
 * SOLID:
 * - Dependency Inversion: domain defines, infrastructure implements
 * - Open/Closed: swap bcrypt → argon2 without touching domain
 */

export interface IPasswordHashingService {
  /**
   * Hash a plain-text password.
   * @param plain - the plain password
   * @returns the hash string
   */
  hash(plain: string): Promise<string>;

  /**
   * Compare a plain-text password against a stored hash.
   * @param plain - the user-supplied password
   * @param hashed - the stored hash
   * @returns true if they match
   */
  compare(plain: string, hashed: string): Promise<boolean>;
}
