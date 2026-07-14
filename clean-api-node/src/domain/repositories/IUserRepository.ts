/**
 * IUserRepository.ts
 *
 * Contract for persisting User aggregates.
 *
 * The domain layer defines this interface; the infrastructure layer
 * provides the concrete implementation (e.g. PrismaUserRepository).
 *
 * SOLID:
 * - Dependency Inversion: domain owns the contract
 * - Liskov Substitution: any implementation must honor this contract
 * - Interface Segregation: only User-related operations here
 *
 * Note: Methods return User entities (or null), never raw DB rows.
 */

import { User } from '../entities/User.js';

export interface IUserRepository {
  /** Find a user by its unique identifier */
  findById(id: string): Promise<User | null>;

  /** Find a user by its email address (case-insensitive) */
  findByEmail(email: string): Promise<User | null>;

  /** Check if a user exists by email (cheaper than findByEmail) */
  existsByEmail(email: string): Promise<boolean>;

  /** Persist a new or updated user aggregate */
  save(user: User): Promise<User>;

  /** Delete a user by id (soft or hard, depending on implementation) */
  delete(id: string): Promise<void>;
}
