/**
 * User.ts
 *
 * User aggregate root.
 *
 * Responsibilities:
 * - Encapsulates user-related business rules
 * - Holds references to Value Objects (Email, Password, UserId)
 * - Emits domain events (UserRegistered, UserLoggedIn)
 * - Protects invariants (e.g. cannot change email to invalid format)
 *
 * Invariants:
 * - Email is always valid (enforced by Email VO)
 * - Password is always hashed when loaded from DB
 * - Role defaults to 'USER'
 *
 * SOLID:
 * - Single Responsibility: represents a User and its rules
 *
 * Note: This entity has NO knowledge of:
 * - How it is persisted (no Prisma, no SQL)
 * - How passwords are hashed (uses Password VO abstraction)
 * - How events are dispatched (just collects them)
 */

import { Entity } from './base/Entity.js';
import { Email } from '../value-objects/Email.js';
import { Password } from '../value-objects/Password.js';
import { UserId } from '../value-objects/UserId.js';
import { DomainEvent } from '../events/base/DomainEvent.js';
import { UserRegistered } from '../events/UserRegistered.js';

export type UserRole = 'ADMIN' | 'USER';

export interface UserProps {
  id?: string;
  email: Email;
  password: Password;
  name: string;
  role?: UserRole;
  isActive?: boolean;
  createdAt?: Date;
  updatedAt?: Date;
}

export class User extends Entity<string> {
  private _email: Email;
  private _password: Password;
  private _name: string;
  private _role: UserRole;
  private _isActive: boolean;
  private _events: DomainEvent[] = [];

  constructor(props: UserProps) {
    super({
      id: props.id,
      createdAt: props.createdAt,
      updatedAt: props.updatedAt
    });
    this._email = props.email;
    this._password = props.password;
    this._name = props.name;
    this._role = props.role ?? 'USER';
    this._isActive = props.isActive ?? true;
  }

  // ==================== Getters ====================

  public get email(): Email {
    return this._email;
  }

  public get password(): Password {
    return this._password;
  }

  public get name(): string {
    return this._name;
  }

  public get role(): UserRole {
    return this._role;
  }

  public get isActive(): boolean {
    return this._isActive;
  }

  public get userId(): UserId {
    return UserId.create(this.id);
  }

  // ==================== Domain Methods ====================

  /**
   * Factory method for creating a new user.
   * Emits a UserRegistered event.
   */
  public static register(props: {
    email: Email;
    password: Password;
    name: string;
    role?: UserRole;
  }): User {
    const user = new User({
      email: props.email,
      password: props.password,
      name: props.name,
      role: props.role ?? 'USER',
      isActive: true
    });

    user._events.push(
      new UserRegistered({
        userId: user.id,
        email: user._email.value,
        name: user._name
      })
    );

    return user;
  }

  /**
   * Update the user's display name.
   */
  public updateName(name: string): void {
    if (!name || name.trim().length < 1) {
      throw new Error('Name cannot be empty');
    }
    if (name.length > 100) {
      throw new Error('Name cannot exceed 100 characters');
    }
    this._name = name.trim();
    this.touch();
  }

  /**
   * Change the user's email.
   */
  public changeEmail(newEmail: Email): void {
    if (this._email.equals(newEmail)) {
      return;
    }
    this._email = newEmail;
    this.touch();
  }

  /**
   * Update the user's password (already hashed).
   */
  public updatePassword(hashedPassword: Password): void {
    if (!hashedPassword.isHashed) {
      throw new Error('Password must be hashed before assigning to user');
    }
    this._password = hashedPassword;
    this.touch();
  }

  /**
   * Deactivate the user account.
   */
  public deactivate(): void {
    this._isActive = false;
    this.touch();
  }

  /**
   * Activate the user account.
   */
  public activate(): void {
    this._isActive = true;
    this.touch();
  }

  /**
   * Check if the user can authenticate (active and password matches).
   * Note: actual password comparison is delegated to IPasswordHashingService
   * in the application layer (domain does not know about bcrypt).
   */
  public canAuthenticate(): boolean {
    return this._isActive;
  }

  /**
   * Check if the user has a specific role.
   */
  public hasRole(role: UserRole): boolean {
    return this._role === role;
  }

  // ==================== Events ====================

  /**
   * Pull and clear all pending domain events.
   * The repository/application layer should call this after persisting.
   */
  public pullEvents(): DomainEvent[] {
    const events = [...this._events];
    this._events = [];
    return events;
  }

  /**
   * Peek at pending events without clearing them.
   */
  public getEvents(): DomainEvent[] {
    return [...this._events];
  }

  // ==================== Serialization ====================

  public toJSON(): Record<string, unknown> {
    return {
      ...super.toJSON(),
      email: this._email.value,
      name: this._name,
      role: this._role,
      isActive: this._isActive
    };
  }
}
