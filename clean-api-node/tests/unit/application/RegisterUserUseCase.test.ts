/**
 * RegisterUserUseCase unit tests.
 *
 * Verifies the orchestration logic with mocked dependencies.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { RegisterUserUseCase } from '../../../src/application/use-cases/auth/RegisterUserUseCase.js';
import { UserAlreadyExistsError } from '../../../src/domain/errors/UserAlreadyExistsError.js';
import type { IUserRepository } from '../../../src/domain/repositories/IUserRepository.js';
import type { IPasswordHashingService } from '../../../src/domain/services/PasswordHashingService.js';
import type { IEventDispatcher } from '../../../src/application/ports/IEventDispatcher.js';
import type { ILogger } from '../../../src/application/ports/ILogger.js';

function createMocks() {
  const userRepository: IUserRepository = {
    findById: vi.fn(),
    findByEmail: vi.fn(),
    existsByEmail: vi.fn().mockResolvedValue(false),
    save: vi.fn().mockImplementation(async (user) => user),
    delete: vi.fn()
  };

  const passwordHasher: IPasswordHashingService = {
    hash: vi.fn().mockResolvedValue('$2b$12$hashedpassword'),
    compare: vi.fn()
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

  return { userRepository, passwordHasher, eventDispatcher, logger };
}

describe('RegisterUserUseCase', () => {
  let mocks: ReturnType<typeof createMocks>;
  let useCase: RegisterUserUseCase;

  beforeEach(() => {
    mocks = createMocks();
    useCase = new RegisterUserUseCase(
      mocks.userRepository,
      mocks.passwordHasher,
      mocks.eventDispatcher,
      mocks.logger
    );
  });

  it('should register a new user successfully', async () => {
    const result = await useCase.execute({
      email: 'user@example.com',
      password: 'ValidPass123',
      name: 'John Doe'
    });

    expect(result.email.value).toBe('user@example.com');
    expect(result.name).toBe('John Doe');
    expect(mocks.userRepository.existsByEmail).toHaveBeenCalledWith('user@example.com');
    expect(mocks.passwordHasher.hash).toHaveBeenCalledWith('ValidPass123');
    expect(mocks.userRepository.save).toHaveBeenCalledOnce();
    expect(mocks.eventDispatcher.dispatchMany).toHaveBeenCalledOnce();
  });

  it('should throw UserAlreadyExistsError if email is taken', async () => {
    mocks.userRepository.existsByEmail = vi.fn().mockResolvedValue(true);

    await expect(
      useCase.execute({
        email: 'taken@example.com',
        password: 'ValidPass123',
        name: 'John Doe'
      })
    ).rejects.toThrow(UserAlreadyExistsError);
  });

  it('should throw on invalid email format', async () => {
    await expect(
      useCase.execute({
        email: 'not-an-email',
        password: 'ValidPass123',
        name: 'John Doe'
      })
    ).rejects.toThrow();
  });

  it('should throw on weak password', async () => {
    await expect(
      useCase.execute({
        email: 'user@example.com',
        password: 'weak',
        name: 'John Doe'
      })
    ).rejects.toThrow();
  });
});
