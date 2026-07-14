/**
 * PrismaUserRepository.ts
 *
 * Prisma implementation of IUserRepository.
 *
 * Purpose:
 * - Translates between domain User entities and Prisma User records
 * - Encapsulates all Prisma-specific query logic for users
 * - This is the ONLY place that knows about Prisma's User model
 *
 * SOLID:
 * - Dependency Inversion: implements the domain's IUserRepository contract
 * - Liskov Substitution: can be swapped with any other IUserRepository impl
 * - Single Responsibility: only persists User aggregates
 */

import { PrismaClient, User as PrismaUserModel } from '@prisma/client';
import { User, UserRole } from '../../../domain/entities/User.js';
import { Email } from '../../../domain/value-objects/Email.js';
import { Password } from '../../../domain/value-objects/Password.js';
import { IUserRepository } from '../../../domain/repositories/IUserRepository.js';
import { getPrismaClient } from '../PrismaClientSingleton.js';

export class PrismaUserRepository implements IUserRepository {
  private readonly prisma: PrismaClient;

  constructor(prisma?: PrismaClient) {
    this.prisma = prisma ?? getPrismaClient();
  }

  async findById(id: string): Promise<User | null> {
    const record = await this.prisma.user.findUnique({ where: { id } });
    return record ? this.toDomain(record) : null;
  }

  async findByEmail(email: string): Promise<User | null> {
    const record = await this.prisma.user.findUnique({
      where: { email: email.toLowerCase() }
    });
    return record ? this.toDomain(record) : null;
  }

  async existsByEmail(email: string): Promise<boolean> {
    const count = await this.prisma.user.count({
      where: { email: email.toLowerCase() }
    });
    return count > 0;
  }

  async save(user: User): Promise<User> {
    const data = this.toPersistence(user);

    // upsert: insert if new, update if existing
    const record = await this.prisma.user.upsert({
      where: { id: user.id },
      create: data,
      update: {
        email: data.email,
        passwordHash: data.passwordHash,
        name: data.name,
        role: data.role,
        isActive: data.isActive
      }
    });

    return this.toDomain(record);
  }

  async delete(id: string): Promise<void> {
    await this.prisma.user.delete({ where: { id } }).catch(() => {
      // Ignore not-found errors on delete
    });
  }

  // ==================== Mappers ====================

  private toDomain(record: PrismaUserModel): User {
    return new User({
      id: record.id,
      email: Email.fromPersistent(record.email),
      password: Password.fromHash(record.passwordHash),
      name: record.name,
      role: record.role as UserRole,
      isActive: record.isActive,
      createdAt: record.createdAt,
      updatedAt: record.updatedAt
    });
  }

  private toPersistence(user: User): {
    id: string;
    email: string;
    passwordHash: string;
    name: string;
    role: UserRole;
    isActive: boolean;
  } {
    return {
      id: user.id,
      email: user.email.value,
      passwordHash: user.password.value,
      name: user.name,
      role: user.role,
      isActive: user.isActive
    };
  }
}
