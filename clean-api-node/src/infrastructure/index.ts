/**
 * Barrel file for the infrastructure layer.
 * Re-exports implementations of domain/application ports.
 */

// Config
export { loadEnvironment, getEnvironment, type Environment } from './config/environment.js';
export { getConfig, type AppConfig } from './config/config.js';

// Database
export { getPrismaClient, disconnectPrisma } from './database/PrismaClientSingleton.js';
export { PrismaUserRepository } from './database/repositories/PrismaUserRepository.js';
export { PrismaRefreshTokenRepository } from './database/repositories/PrismaRefreshTokenRepository.js';

// Auth
export { JwtTokenService } from './auth/JwtTokenService.js';
export { BcryptPasswordHasher } from './auth/BcryptPasswordHasher.js';

// Logger
export { PinoLogger } from './logger/PinoLogger.js';

// HTTP
export { HttpClient } from './http/HttpClient.js';

// Events
export { InMemoryEventDispatcher } from './events/InMemoryEventDispatcher.js';
