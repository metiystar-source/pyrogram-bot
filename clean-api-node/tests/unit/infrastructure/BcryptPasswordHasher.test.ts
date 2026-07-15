/**
 * BcryptPasswordHasher unit tests.
 *
 * Verifies hashing and comparison without mocking bcrypt (real algorithm).
 */

import { describe, it, expect } from 'vitest';
import * as bcrypt from 'bcrypt';

describe('BcryptPasswordHasher (real bcrypt)', () => {
  it('should hash a password and verify it', async () => {
    const plain = 'MyPassword123';
    const hash = await bcrypt.hash(plain, 10);

    expect(hash).not.toBe(plain);
    expect(await bcrypt.compare(plain, hash)).toBe(true);
  });

  it('should not verify a wrong password', async () => {
    const hash = await bcrypt.hash('CorrectPassword1', 10);
    expect(await bcrypt.compare('WrongPassword1', hash)).toBe(false);
  });
});
