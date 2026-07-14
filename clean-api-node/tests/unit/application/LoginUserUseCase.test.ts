/**
 * LoginUserUseCase unit tests.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { LoginUserUseCase } from '../../../src/application/use-cases/auth/LoginUserUseCase.js';
import { InvalidCredentialsError } from '../../../src/domain/errors/InvalidCredentialsError.js';
import { User } from '../../../src/domain/entities/User.js';
import { Email } from '../../../src/domain/value-objects/Email.js';
import { Password } from '../../../src/domain/value-objects/Password.js';
import type { IUserRepository } from '../../../src/domain/repositories/IUserRepository.js';
import type { IRefreshTokenRepository } from '../../../src/domain/repositories/IRefreshTokenRepository.js';
import type { IPasswordHashingService } from '../../../src/domain/services/PasswordHashingService.js';
import type { ITokenService } from '../../../src/application/ports/ITokenService.js';
import type { IEventDispatcher } from '../../../src/application/ports/IEventDispatcher.js';
import type { ILogger } from '../../../src/application/ports/ILogger.js';

function createActiveUser(): User {
  return new User({
    id: 'user-123',
    email: Email.create('user@example.com'),
    password: Password.fromHash('$2b$12$hashedpassword'),
    name: 'John Doe',
    role: 'USER',
    isActive: true
  });
}

function createMocks() {
  const userRepository: IUserRepository = {
    findById: vi.fn(),
    findByEmail: vi.fn().mockResolvedValue(createActiveUser()),
    existsByEmail: vi.fn(),
    save: vi.fn(),
    delete: vi.fn()
  };

  const refreshTokenRepository: IRefreshTokenRepository = {
    save: vi.fn().mockImplementation(async (t) => t),
    findByToken: vi.fn(),
    revoke: vi.fn(),
    revokeAllForUser: vi.fn(),
    deleteExpired: vi.fn()
  };

  const passwordHasher: IPasswordHashingService = {
    hash: vi.fn(),
    compare: vi.fn().mockResolvedValue(true)
  };

  const tokenService: ITokenService = {
    generateAccessToken: vi.fn().mockResolvedValue('access-token'),
    generateRefreshToken: vi.fn().mockResolvedValue('refresh-token'),
    verifyAccessToken: vi.fn(),
    decodeRefreshToken: vi.fn(),
    getAccessTokenTtlSeconds: vi.fn().mockReturnValue(900),
    getRefreshTokenTtlMs: vi.fn().mockReturnValue(7 * 24 * 60 * 60 * 1000)
  };

  const eventDispatcher: IEventDispatcher = {
    dispatch: vi.fn().mockResolvedValue(undefined),
    dispatchMany: vi.fn().mockResolvedValue(undefined),
    subscribe: vi.fn()
  };

  const logger: ILogger = {
    debug: vi.fn(),
    info: vi.fn(),
    warn: vi.fn(),
    error: vi.fn(),
    fatal: vi.fn(),
    child: vi.fn().mockReturnThis()
  };

  return { userRepository, refreshTokenRepository, passwordHasher, tokenService, eventDispatcher, logger };
}

describe('LoginUserUseCase', () => {
  let mocks: ReturnType<typeof createMocks>;
  let useCase: LoginUserUseCase;

  beforeEach(() => {
    mocks = createMocks();
    useCase = new LoginUserUseCase(
      mocks.userRepository,
      mocks.refreshTokenRepository,
      mocks.passwordHasher,
      mocks.tokenService,
      mocks.eventDispatcher,
      mocks.logger
    );
  });

  it('should login successfully with valid credentials', async () => {
    const result = await useCase.execute({
      email: 'user@example.com',
      password: 'ValidPass123'
    });

    expect(result.accessToken).toBe('access-token');
    expect(result.refreshToken).toBe('refresh-token');
    expect(result.tokenType).toBe('Bearer');
    expect(result.expiresIn).toBe(900);
    expect(mocks.refreshTokenRepository.save).toHaveBeenCalledOnce();
    expect(mocks.eventDispatcher.dispatch).toHaveBeenCalledOnce();
  });

  it('should throw InvalidCredentialsError if user not found', async () => {
    mocks.userRepository.findByEmail = vi.fn().mockResolvedValue(null);

    await expect(
      useCase.execute({ email: 'nobody@example.com', password: 'ValidPass123' })
    ).rejects.toThrow(InvalidCredentialsError);
  });

  it('should throw InvalidCredentialsError if password does not match', async () => {
    mocks.passwordHasher.compare = vi.fn().mockResolvedValue(false);

    await expect(
      useCase.execute({ email: 'user@example.com', password: 'WrongPassword1' })
    ).rejects.toThrow(InvalidCredentialsError);
  });
});
