/**
 * BcryptPasswordHasher.ts
 *
 * Implementation of IPasswordHashingService using bcrypt.
 *
 * Purpose:
 * - Hashes plain-text passwords with a configurable salt rounds
 * - Compares plain vs hashed passwords in constant time
 *
 * SOLID:
 * - Dependency Inversion: implements the domain contract
 * - Single Responsibility: only hashes and verifies passwords
 */

import * as bcrypt from 'bcrypt';
import { IPasswordHashingService } from '../../domain/services/PasswordHashingService.js';
import { getConfig } from '../config/config.js';

export class BcryptPasswordHasher implements IPasswordHashingService {
  private readonly saltRounds: number;

  constructor() {
    const config = getConfig();
    this.saltRounds = config.bcrypt.saltRounds;
  }

  async hash(plain: string): Promise<string> {
    return bcrypt.hash(plain, this.saltRounds);
  }

  async compare(plain: string, hashed: string): Promise<boolean> {
    return bcrypt.compare(plain, hashed);
  }
}
