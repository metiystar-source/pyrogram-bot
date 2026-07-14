/**
 * Barrel file for the application layer.
 * Re-exports use cases, DTOs, and ports for convenient imports.
 */

// Use Cases - Auth
export { RegisterUserUseCase } from './use-cases/auth/RegisterUserUseCase.js';
export { LoginUserUseCase } from './use-cases/auth/LoginUserUseCase.js';
export { RefreshTokenUseCase } from './use-cases/auth/RefreshTokenUseCase.js';
export { LogoutUserUseCase } from './use-cases/auth/LogoutUserUseCase.js';

// Use Cases - User
export { GetUserProfileUseCase } from './use-cases/user/GetUserProfileUseCase.js';
export { UpdateUserProfileUseCase } from './use-cases/user/UpdateUserProfileUseCase.js';

// DTOs - Auth
export { type RegisterUserDto } from './dtos/auth/RegisterUserDto.js';
export { type LoginUserDto } from './dtos/auth/LoginUserDto.js';
export { type RefreshTokenDto } from './dtos/auth/RefreshTokenDto.js';
export { type LogoutUserDto } from './dtos/auth/LogoutUserDto.js';
export { type TokenResponseDto } from './dtos/auth/TokenResponseDto.js';

// DTOs - User
export { type UserProfileDto } from './dtos/user/UserProfileDto.js';
export { type UpdateUserProfileDto } from './dtos/user/UpdateUserProfileDto.js';

// Ports
export { type ITokenService, type TokenPayload } from './ports/ITokenService.js';
export { type IPasswordHasher } from './ports/IPasswordHasher.js';
export { type IEventDispatcher, type EventHandler } from './ports/IEventDispatcher.js';
export { type ILogger } from './ports/ILogger.js';

// Services
export { AuthApplicationService } from './services/AuthApplicationService.js';

// Validators
export { RegisterUserValidator, RegisterUserSchema } from './validators/auth/RegisterUserValidator.js';
export { LoginUserValidator, LoginUserSchema } from './validators/auth/LoginUserValidator.js';
