/**
 * PrismaUserRepository integration tests.
 *
 * These tests require a running PostgreSQL database.
 * They are skipped unless DATABASE_URL is set in the environment.
 *
 * Run with: DATABASE_URL=... npm test -- integration
 */

import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { PrismaClient } from '@prisma/client';
import { PrismaUserRepository } from '../../../src/infrastructure/database/repositories/PrismaUserRepository.js';
import { User } from '../../../src/domain/entities/User.js';
import { Email } from '../../../src/domain/value-objects/Email.js';
import { Password } from '../../../src/domain/value-objects/Password.js';

const SKIP = !process.env['DATABASE_URL'] || process.env['SKIP_INTEGRATION'] === '1';

const describeOrSkip = SKIP ? describe.skip : describe;

describeOrSkip('PrismaUserRepository (integration)', () => {
  let prisma: PrismaClient;
  let repository: PrismaUserRepository;

  beforeAll(() => {
    prisma = new PrismaClient();
    repository = new PrismaUserRepository(prisma);
  });

  afterAll(async () => {
    await prisma.$disconnect();
  });

  beforeEach(async () => {
    await prisma.user.deleteMany();
  });

  it('should save and find a user by email', async () => {
    const user = User.register({
      email: Email.create('integration@example.com'),
      password: Password.fromHash('$2b$12$hashedpassword'),
      name: 'Integration Test'
    });

    await repository.save(user);

    const found = await repository.findByEmail('integration@example.com');
    expect(found).not.toBeNull();
    expect(found!.email.value).toBe('integration@example.com');
  });

  it('should check existence by email', async () => {
    const existsBefore = await repository.existsByEmail('check@example.com');
    expect(existsBefore).toBe(false);

    const user = User.register({
      email: Email.create('check@example.com'),
      password: Password.fromHash('$2b$12$hashedpassword'),
      name: 'Check'
    });
    await repository.save(user);

    const existsAfter = await repository.existsByEmail('check@example.com');
    expect(existsAfter).toBe(true);
  });

  it('should delete a user by id', async () => {
    const user = User.register({
      email: Email.create('delete@example.com'),
      password: Password.fromHash('$2b$12$hashedpassword'),
      name: 'Delete Me'
    });
    await repository.save(user);

    await repository.delete(user.id);

    const found = await repository.findById(user.id);
    expect(found).toBeNull();
  });
});
