/**
 * Barrel file for the infrastructure layer.
 * Re-exports implementations of domain/application ports.
 */

// Config
export {
  loadEnvironment,
  getEnvironment,
  resetEnvironmentCache,
  type Environment
} from './config/environment.js';
export {
  getConfig,
  getConfigSnapshot,
  resetConfigCache,
  type AppConfig,
  type AppEnv
} from './config/config.js';

// Database
export { getPrismaClient, disconnectPrisma } from './database/PrismaClientSingleton.js';
export { PrismaUserRepository } from './database/repositories/PrismaUserRepository.js';
export { PrismaRefreshTokenRepository } from './database/repositories/PrismaRefreshTokenRepository.js';

// Auth
export { JwtTokenService } from './auth/JwtTokenService.js';
export { BcryptPasswordHasher } from './auth/BcryptPasswordHasher.js';

// Logger
export { PinoLogger } from './logger/PinoLogger.js';
export { LoggerFactory } from './logger/LoggerFactory.js';
export { logContext, type LogContextData } from './logger/LogContext.js';
export { serializeError, type SerializedError } from './logger/ErrorSerializer.js';
export { classifyError, type ErrorClassification, type ErrorClass, type LogLevel } from './logger/ErrorTaxonomy.js';
export { GlobalErrorHandler, type GlobalErrorHandlerOptions } from './logger/GlobalErrorHandler.js';
export { AuditLogger, type AuditEvent, type AuditOutcome } from './logger/AuditLogger.js';

// HTTP
export { HttpClient } from './http/HttpClient.js';

// Events
export { InMemoryEventDispatcher } from './events/InMemoryEventDispatcher.js';
