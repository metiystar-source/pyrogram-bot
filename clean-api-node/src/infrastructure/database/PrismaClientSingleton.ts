/**
 * PrismaClientSingleton.ts
 *
 * Manages a single instance of PrismaClient across the application.
 *
 * Purpose:
 * - Prevents multiple PrismaClient instances in development (hot reload)
 * - Configures connection pooling and logging
 * - Provides graceful shutdown hook
 *
 * SOLID:
 * - Single Responsibility: only manages the PrismaClient lifecycle
 */

import { PrismaClient } from '@prisma/client';
import { getConfig } from '../config/config.js';

let prismaClient: PrismaClient | null = null;

declare global {
  // eslint-disable-next-line no-var
  var __prismaClient: PrismaClient | undefined;
}

export function getPrismaClient(): PrismaClient {
  if (prismaClient) {
    return prismaClient;
  }

  // In development, reuse the global instance to prevent duplicates from hot reload
  const config = getConfig();

  if (config.app.isDevelopment && globalThis.__prismaClient) {
    prismaClient = globalThis.__prismaClient;
    return prismaClient;
  }

  prismaClient = new PrismaClient({
    log: config.app.isDevelopment
      ? ['query', 'info', 'warn', 'error']
      : ['error'],
    datasources: {
      db: {
        url: config.database.url
      }
    }
  });

  if (config.app.isDevelopment) {
    globalThis.__prismaClient = prismaClient;
  }

  return prismaClient;
}

/**
 * Disconnect from the database. Call on graceful shutdown.
 */
export async function disconnectPrisma(): Promise<void> {
  if (prismaClient) {
    await prismaClient.$disconnect();
    prismaClient = null;
    if (globalThis.__prismaClient) {
      globalThis.__prismaClient = undefined;
    }
  }
}
