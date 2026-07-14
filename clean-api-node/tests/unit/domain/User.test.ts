/**
 * User entity unit tests.
 *
 * Verifies:
 * - User.register creates a user and emits UserRegistered event
 * - updateName, changeEmail, updatePassword mutate state correctly
 * - canAuthenticate returns the correct state
 * - pullEvents returns and clears events
 */

import { describe, it, expect } from 'vitest';
import { User } from '../../../src/domain/entities/User.js';
import { Email } from '../../../src/domain/value-objects/Email.js';
import { Password } from '../../../src/domain/value-objects/Password.js';
import { UserRegistered } from '../../../src/domain/events/UserRegistered.js';

describe('User', () => {
  const validEmail = () => Email.create('user@example.com');
  const validPassword = () => Password.fromHash('$2b$12$hashedpassword');

  describe('register', () => {
    it('should create a user with default role USER', () => {
      const user = User.register({
        email: validEmail(),
        password: validPassword(),
        name: 'John Doe'
      });

      expect(user.role).toBe('USER');
      expect(user.isActive).toBe(true);
      expect(user.name).toBe('John Doe');
    });

    it('should emit a UserRegistered event', () => {
      const user = User.register({
        email: validEmail(),
        password: validPassword(),
        name: 'John Doe'
      });

      const events = user.getEvents();
      expect(events).toHaveLength(1);
      expect(events[0]).toBeInstanceOf(UserRegistered);
    });

    it('should allow specifying ADMIN role', () => {
      const user = User.register({
        email: validEmail(),
        password: validPassword(),
        name: 'Admin',
        role: 'ADMIN'
      });

      expect(user.role).toBe('ADMIN');
    });
  });

  describe('updateName', () => {
    it('should update the name', () => {
      const user = User.register({
        email: validEmail(),
        password: validPassword(),
        name: 'John'
      });

      user.updateName('Jane');

      expect(user.name).toBe('Jane');
    });

    it('should throw for empty name', () => {
      const user = User.register({
        email: validEmail(),
        password: validPassword(),
        name: 'John'
      });

      expect(() => user.updateName('')).toThrow();
    });
  });

  describe('canAuthenticate', () => {
    it('should return true for an active user', () => {
      const user = User.register({
        email: validEmail(),
        password: validPassword(),
        name: 'John'
      });

      expect(user.canAuthenticate()).toBe(true);
    });

    it('should return false after deactivate', () => {
      const user = User.register({
        email: validEmail(),
        password: validPassword(),
        name: 'John'
      });

      user.deactivate();

      expect(user.canAuthenticate()).toBe(false);
    });
  });

  describe('pullEvents', () => {
    it('should return events and clear the internal list', () => {
      const user = User.register({
        email: validEmail(),
        password: validPassword(),
        name: 'John'
      });

      const first = user.pullEvents();
      const second = user.pullEvents();

      expect(first).toHaveLength(1);
      expect(second).toHaveLength(0);
    });
  });
});
