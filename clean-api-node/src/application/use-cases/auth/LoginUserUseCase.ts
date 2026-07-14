/**
 * LoginUserUseCase.ts
 *
 * Use case: Authenticate a user and issue tokens.
 *
 * Flow:
 * 1. Find user by email
 * 2. Verify the user exists and can authenticate (isActive)
 * 3. Compare the password hash
 * 4. Generate access and refresh tokens via ITokenService
 * 5. Persist the refresh token via IRefreshTokenRepository
 * 6. Dispatch UserLoggedIn event
 * 7. Return TokenResponseDto
 *
 * SOLID:
 * - Single Responsibility: only handles login
 * - Dependency Inversion: depends on ports, not infrastructure
 */

import { Email } from '../../../domain/value-objects/Email.js';
import { InvalidCredentialsError } from '../../../domain/errors/InvalidCredentialsError.js';
import { IUserRepository } from '../../../domain/repositories/IUserRepository.js';
import { IRefreshTokenRepository } from '../../../domain/repositories/IRefreshTokenRepository.js';
import { IPasswordHashingService } from '../../../domain/services/PasswordHashingService.js';
import { RefreshToken } from '../../../domain/entities/RefreshToken.js';
import { UserLoggedIn } from '../../../domain/events/UserLoggedIn.js';
import { ITokenService, TokenPayload } from '../../ports/ITokenService.js';
import { IEventDispatcher } from '../../ports/IEventDispatcher.js';
import { ILogger } from '../../ports/ILogger.js';
import { LoginUserDto } from '../../dtos/auth/LoginUserDto.js';
import { TokenResponseDto } from '../../dtos/auth/TokenResponseDto.js';

export class LoginUserUseCase {
  constructor(
    private readonly userRepository: IUserRepository,
    private readonly refreshTokenRepository: IRefreshTokenRepository,
    private readonly passwordHasher: IPasswordHashingService,
    private readonly tokenService: ITokenService,
    private readonly eventDispatcher: IEventDispatcher,
    private readonly logger: ILogger
  ) {}

  async execute(dto: LoginUserDto): Promise<TokenResponseDto> {
    this.logger.info('LoginUserUseCase.execute', { email: dto.email });

    // 1. Validate email format (early failure)
    const email = Email.create(dto.email);

    // 2. Find user
    const user = await this.userRepository.findByEmail(email.value);
    if (!user) {
      throw new InvalidCredentialsError();
    }

    // 3. Check active status
    if (!user.canAuthenticate()) {
      throw new InvalidCredentialsError();
    }

    // 4. Verify password
    const passwordMatches = await this.passwordHasher.compare(
      dto.password,
      user.password.value
    );
    if (!passwordMatches) {
      throw new InvalidCredentialsError();
    }

    // 5. Generate tokens
    const payload: TokenPayload = {
      userId: user.id,
      email: user.email.value,
      role: user.role
    };

    const accessToken = await this.tokenService.generateAccessToken(payload);
    const refreshTokenValue = await this.tokenService.generateRefreshToken(payload);

    // 6. Persist refresh token
    const refreshToken = RefreshToken.create(user.id, this.tokenService.getRefreshTokenTtlMs());
    // Override the random token with the JWT-based refresh token
    // (RefreshToken.create uses randomUUID; here we override with JWT)
    (refreshToken as unknown as { _token: string })._token = refreshTokenValue;

    await this.refreshTokenRepository.save(refreshToken);

    // 7. Dispatch event
    await this.eventDispatcher.dispatch(
      new UserLoggedIn({ userId: user.id })
    );

    this.logger.info('User logged in successfully', { userId: user.id });

    // 8. Return response
    return {
      accessToken,
      refreshToken: refreshTokenValue,
      expiresIn: this.tokenService.getAccessTokenTtlSeconds(),
      tokenType: 'Bearer'
    };
  }
}
