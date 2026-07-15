/**
 * PrismaRefreshTokenRepository.ts
 *
 * Prisma implementation of IRefreshTokenRepository.
 */

import { PrismaClient, RefreshToken as PrismaRefreshTokenModel } from '@prisma/client';
import { RefreshToken } from '../../../domain/entities/RefreshToken.js';
import { IRefreshTokenRepository } from '../../../domain/repositories/IRefreshTokenRepository.js';
import { getPrismaClient } from '../PrismaClientSingleton.js';

export class PrismaRefreshTokenRepository implements IRefreshTokenRepository {
  private readonly prisma: PrismaClient;

  constructor(prisma?: PrismaClient) {
    this.prisma = prisma ?? getPrismaClient();
  }

  async save(token: RefreshToken): Promise<RefreshToken> {
    const record = await this.prisma.refreshToken.upsert({
      where: { id: token.id },
      create: {
        id: token.id,
        token: token.token,
        userId: token.userId,
        expiresAt: token.expiresAt,
        isRevoked: token.isRevoked
      },
      update: {
        isRevoked: token.isRevoked
      }
    });

    return this.toDomain(record);
  }

  async findByToken(token: string): Promise<RefreshToken | null> {
    const record = await this.prisma.refreshToken.findUnique({
      where: { token }
    });
    return record ? this.toDomain(record) : null;
  }

  async revoke(token: string): Promise<void> {
    await this.prisma.refreshToken.updateMany({
      where: { token },
      data: { isRevoked: true }
    });
  }

  async revokeAllForUser(userId: string): Promise<void> {
    await this.prisma.refreshToken.updateMany({
      where: { userId, isRevoked: false },
      data: { isRevoked: true }
    });
  }

  async deleteExpired(): Promise<number> {
    const result = await this.prisma.refreshToken.deleteMany({
      where: { expiresAt: { lt: new Date() } }
    });
    return result.count;
  }

  // ==================== Mappers ====================

  private toDomain(record: PrismaRefreshTokenModel): RefreshToken {
    return new RefreshToken({
      id: record.id,
      token: record.token,
      userId: record.userId,
      expiresAt: record.expiresAt,
      isRevoked: record.isRevoked,
      createdAt: record.createdAt,
      updatedAt: record.updatedAt
    });
  }
}
