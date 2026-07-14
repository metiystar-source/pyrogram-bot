/**
 * DependencyContainer.ts
 *
 * Composition Root for the entire application.
 *
 * Purpose:
 * - Wires all dependencies together in a single place
 * - Instantiates infrastructure implementations and injects them into use cases
 * - Exposes a single object that app.ts uses to build the Express app
 *
 * SOLID:
 * - Single Responsibility: only wires dependencies (no business logic)
 * - Dependency Inversion: outer layer depends on inner layer contracts
 *
 * Note: This is the ONLY file that knows about concrete implementations
 * from all layers. Once wired, the rest of the app works against interfaces.
 */

import { loadEnvironment } from '../infrastructure/config/environment.js';
import { getConfig, getConfigSnapshot, type AppConfig } from '../infrastructure/config/config.js';
import { PinoLogger } from '../infrastructure/logger/PinoLogger.js';
import { getPrismaClient, disconnectPrisma } from '../infrastructure/database/PrismaClientSingleton.js';
import { PrismaUserRepository } from '../infrastructure/database/repositories/PrismaUserRepository.js';
import { PrismaRefreshTokenRepository } from '../infrastructure/database/repositories/PrismaRefreshTokenRepository.js';
import { JwtTokenService } from '../infrastructure/auth/JwtTokenService.js';
import { BcryptPasswordHasher } from '../infrastructure/auth/BcryptPasswordHasher.js';
import { InMemoryEventDispatcher } from '../infrastructure/events/InMemoryEventDispatcher.js';
import { AuditLogger } from '../infrastructure/logger/AuditLogger.js';

import { ILogger } from '../application/ports/ILogger.js';
import { ITokenService } from '../application/ports/ITokenService.js';
import { IEventDispatcher } from '../application/ports/IEventDispatcher.js';

import { IUserRepository } from '../domain/repositories/IUserRepository.js';
import { IRefreshTokenRepository } from '../domain/repositories/IRefreshTokenRepository.js';
import { IPasswordHashingService } from '../domain/services/PasswordHashingService.js';

import { RegisterUserUseCase } from '../application/use-cases/auth/RegisterUserUseCase.js';
import { LoginUserUseCase } from '../application/use-cases/auth/LoginUserUseCase.js';
import { RefreshTokenUseCase } from '../application/use-cases/auth/RefreshTokenUseCase.js';
import { LogoutUserUseCase } from '../application/use-cases/auth/LogoutUserUseCase.js';
import { GetUserProfileUseCase } from '../application/use-cases/user/GetUserProfileUseCase.js';
import { UpdateUserProfileUseCase } from '../application/use-cases/user/UpdateUserProfileUseCase.js';

import { AuthApplicationService } from '../application/services/AuthApplicationService.js';
import { AuthController } from '../interfaces/http/controllers/AuthController.js';
import { UserController } from '../interfaces/http/controllers/UserController.js';

/**
 * Holds all wired dependencies for the application.
 */
export interface DependencyContainer {
  // Config
  config: AppConfig;

  // Infrastructure
  logger: ILogger;
  tokenService: ITokenService;
  eventDispatcher: IEventDispatcher;
  prisma: ReturnType<typeof getPrismaClient>;

  // Repositories
  userRepository: IUserRepository;
  refreshTokenRepository: IRefreshTokenRepository;

  // Domain services
  passwordHasher: IPasswordHashingService;

  // Use cases
  registerUserUseCase: RegisterUserUseCase;
  loginUserUseCase: LoginUserUseCase;
  refreshTokenUseCase: RefreshTokenUseCase;
  logoutUserUseCase: LogoutUserUseCase;
  getUserProfileUseCase: GetUserProfileUseCase;
  updateUserProfileUseCase: UpdateUserProfileUseCase;

  // Application services
  authApplicationService: AuthApplicationService;

  // Audit
  auditLogger: AuditLogger;

  // Controllers
  authController: AuthController;
  userController: UserController;

  // Lifecycle
  shutdown: () => Promise<void>;
}

let container: DependencyContainer | null = null;

/**
 * Initialize all dependencies and return the wired container.
 * Idempotent: returns the cached instance on subsequent calls.
 */
export function initializeContainer(): DependencyContainer {
  if (container) {
    return container;
  }

  // 1. Load & validate environment
  loadEnvironment();
  const config = getConfig();

  // 2. Infrastructure: Logger
  const logger = new PinoLogger();

  logger.info('Initializing dependency container...');

  // 3. Infrastructure: Database
  const prisma = getPrismaClient();

  // 4. Infrastructure: Auth services
  const tokenService = new JwtTokenService();
  const passwordHasher = new BcryptPasswordHasher();

  // 5. Infrastructure: Event dispatcher
  const eventDispatcher = new InMemoryEventDispatcher(logger);

  // 6. Repositories
  const userRepository = new PrismaUserRepository(prisma);
  const refreshTokenRepository = new PrismaRefreshTokenRepository(prisma);

  // 7. Use cases
  const registerUserUseCase = new RegisterUserUseCase(
    userRepository,
    passwordHasher,
    eventDispatcher,
    logger
  );

  const loginUserUseCase = new LoginUserUseCase(
    userRepository,
    refreshTokenRepository,
    passwordHasher,
    tokenService,
    eventDispatcher,
    logger
  );

  const refreshTokenUseCase = new RefreshTokenUseCase(
    refreshTokenRepository,
    tokenService,
    logger
  );

  const logoutUserUseCase = new LogoutUserUseCase(refreshTokenRepository, logger);

  const getUserProfileUseCase = new GetUserProfileUseCase(userRepository, logger);

  const updateUserProfileUseCase = new UpdateUserProfileUseCase(userRepository, logger);

  // 8. Application services (façades)
  const authApplicationService = new AuthApplicationService(
    registerUserUseCase,
    loginUserUseCase,
    refreshTokenUseCase,
    logoutUserUseCase
  );

  // 9. Audit logger
  const auditLogger = new AuditLogger(logger.child({ component: 'audit' }));

  // 10. Controllers
  const authController = new AuthController(authApplicationService);
  const userController = new UserController(getUserProfileUseCase, updateUserProfileUseCase);

  container = {
    config,
    logger,
    tokenService,
    eventDispatcher,
    prisma,
    userRepository,
    refreshTokenRepository,
    passwordHasher,
    registerUserUseCase,
    loginUserUseCase,
    refreshTokenUseCase,
    logoutUserUseCase,
    getUserProfileUseCase,
    updateUserProfileUseCase,
    authApplicationService,
    auditLogger,
    authController,
    userController,
    shutdown: async () => {
      logger.info('Shutting down dependencies...');
      await disconnectPrisma();
      logger.info('All dependencies shut down.');
    }
  };

  logger.info('Dependency container initialized.');

  // Log a snapshot of the active configuration (secrets are masked)
  // This is extremely useful for debugging startup issues
  logger.info('Active configuration', { snapshot: getConfigSnapshot() });

  return container;
}

/**
 * Get the initialized container. Throws if not initialized.
 */
export function getContainer(): DependencyContainer {
  if (!container) {
    return initializeContainer();
  }
  return container;
}
