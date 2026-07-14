/**
 * AuthApplicationService.ts
 *
 * Façade that exposes multiple auth-related use cases under a single interface.
 *
 * Purpose:
 * - Simplifies consumption for controllers that need multiple auth operations
 * - Groups related use cases for discoverability
 *
 * Usage:
 *   const auth = container.authApplicationService;
 *   await auth.register(dto);
 *   await auth.login(dto);
 *
 * SOLID:
 * - Interface Segregation: each use case remains independent and testable
 *   This façade is a convenience, not a replacement
 */

import { RegisterUserUseCase } from '../use-cases/auth/RegisterUserUseCase.js';
import { LoginUserUseCase } from '../use-cases/auth/LoginUserUseCase.js';
import { RefreshTokenUseCase } from '../use-cases/auth/RefreshTokenUseCase.js';
import { LogoutUserUseCase } from '../use-cases/auth/LogoutUserUseCase.js';
import { RegisterUserDto } from '../dtos/auth/RegisterUserDto.js';
import { LoginUserDto } from '../dtos/auth/LoginUserDto.js';
import { RefreshTokenDto } from '../dtos/auth/RefreshTokenDto.js';
import { LogoutUserDto } from '../dtos/auth/LogoutUserDto.js';
import { TokenResponseDto } from '../dtos/auth/TokenResponseDto.js';

export class AuthApplicationService {
  constructor(
    private readonly registerUseCase: RegisterUserUseCase,
    private readonly loginUseCase: LoginUserUseCase,
    private readonly refreshUseCase: RefreshTokenUseCase,
    private readonly logoutUseCase: LogoutUserUseCase
  ) {}

  async register(dto: RegisterUserDto): Promise<{ id: string; email: string }> {
    const user = await this.registerUseCase.execute(dto);
    return { id: user.id, email: user.email.value };
  }

  async login(dto: LoginUserDto): Promise<TokenResponseDto> {
    return this.loginUseCase.execute(dto);
  }

  async refresh(dto: RefreshTokenDto): Promise<TokenResponseDto> {
    return this.refreshUseCase.execute(dto);
  }

  async logout(dto: LogoutUserDto): Promise<void> {
    return this.logoutUseCase.execute(dto);
  }
}
