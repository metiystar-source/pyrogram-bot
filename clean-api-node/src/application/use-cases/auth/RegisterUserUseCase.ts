/**
 * RegisterUserUseCase.ts
 *
 * Use case: Register a new user.
 *
 * Flow:
 * 1. Validate the input DTO (Email and Password VOs handle their own validation)
 * 2. Check if a user with the same email already exists (uniqueness)
 * 3. Hash the password using IPasswordHasher
 * 4. Create the User entity via the register() factory (emits UserRegistered event)
 * 5. Persist the user via IUserRepository
 * 6. Dispatch domain events via IEventDispatcher
 * 7. Return the created user
 *
 * SOLID:
 * - Single Responsibility: only handles user registration
 * - Dependency Inversion: depends on IUserRepository, IPasswordHasher, IEventDispatcher (ports)
 *
 * Note: This use case is async and framework-agnostic.
 */

import { User } from '../../../domain/entities/User.js';
import { Email } from '../../../domain/value-objects/Email.js';
import { Password } from '../../../domain/value-objects/Password.js';
import { UserAlreadyExistsError } from '../../../domain/errors/UserAlreadyExistsError.js';
import { IUserRepository } from '../../../domain/repositories/IUserRepository.js';
import { IPasswordHashingService } from '../../../domain/services/PasswordHashingService.js';
import { IEventDispatcher } from '../../ports/IEventDispatcher.js';
import { ILogger } from '../../ports/ILogger.js';
import { RegisterUserDto } from '../../dtos/auth/RegisterUserDto.js';

export class RegisterUserUseCase {
  constructor(
    private readonly userRepository: IUserRepository,
    private readonly passwordHasher: IPasswordHashingService,
    private readonly eventDispatcher: IEventDispatcher,
    private readonly logger: ILogger
  ) {}

  async execute(dto: RegisterUserDto): Promise<User> {
    this.logger.info('RegisterUserUseCase.execute', { email: dto.email });

    // 1. Create Value Objects (validation happens in constructors)
    const email = Email.create(dto.email);
    const plainPassword = Password.create(dto.password);

    // 2. Check uniqueness
    const exists = await this.userRepository.existsByEmail(email.value);
    if (exists) {
      throw new UserAlreadyExistsError(email.value);
    }

    // 3. Hash the password
    const hashed = await this.passwordHasher.hash(plainPassword.value);
    const hashedPassword = Password.fromHash(hashed);

    // 4. Create the User entity
    const user = User.register({
      email,
      password: hashedPassword,
      name: dto.name
    });

    // 5. Persist
    const saved = await this.userRepository.save(user);

    // 6. Dispatch events
    const events = saved.pullEvents();
    await this.eventDispatcher.dispatchMany(events);

    this.logger.info('User registered successfully', { userId: saved.id });

    return saved;
  }
}
