/**
 * AuditLogger unit tests.
 *
 * Verifies that audit events are logged at the correct level
 * (INFO for success, WARN for failure/denied) and with the right metadata.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { AuditLogger, type AuditEvent } from '../../../../src/infrastructure/logger/AuditLogger.js';
import type { ILogger } from '../../../../src/application/ports/ILogger.js';

function createMockLogger(): ILogger & { calls: Array<{ level: string; msg: string; meta: unknown }> } {
  const calls: Array<{ level: string; msg: string; meta: unknown }> = [];

  const logger: ILogger = {
    trace: vi.fn((msg, meta) => calls.push({ level: 'trace', msg, meta })),
    debug: vi.fn((msg, meta) => calls.push({ level: 'debug', msg, meta })),
    info: vi.fn((msg, meta) => calls.push({ level: 'info', msg, meta })),
    warn: vi.fn((msg, meta) => calls.push({ level: 'warn', msg, meta })),
    error: vi.fn((msg, meta) => calls.push({ level: 'error', msg, meta })),
    fatal: vi.fn((msg, meta) => calls.push({ level: 'fatal', msg, meta })),
    child: vi.fn().mockReturnThis(),
    forCategory: vi.fn().mockReturnThis()
  };

  return { ...logger, calls };
}

describe('AuditLogger', () => {
  let mockLogger: ReturnType<typeof createMockLogger>;
  let auditLogger: AuditLogger;

  beforeEach(() => {
    mockLogger = createMockLogger();
    auditLogger = new AuditLogger(mockLogger);
  });

  describe('logRegistration', () => {
    it('should log a successful registration at INFO level', () => {
      const event: AuditEvent = {
        actor: { userId: 'user-1', email: 'user@example.com', ip: '127.0.0.1' },
        action: 'register',
        outcome: 'success'
      };

      auditLogger.logRegistration(event);

      expect(mockLogger.calls).toHaveLength(1);
      expect(mockLogger.calls[0]!.level).toBe('info');
      expect(mockLogger.calls[0]!.msg).toBe('AUDIT: USER_REGISTERED');
    });
  });

  describe('logLogin', () => {
    it('should log a successful login at INFO level', () => {
      const event: AuditEvent = {
        actor: { userId: 'user-1', email: 'user@example.com', ip: '127.0.0.1' },
        action: 'login',
        outcome: 'success'
      };

      auditLogger.logLogin(event);

      expect(mockLogger.calls[0]!.level).toBe('info');
      expect(mockLogger.calls[0]!.msg).toBe('AUDIT: USER_LOGIN');
    });

    it('should log a failed login at WARN level', () => {
      const event: AuditEvent = {
        actor: { email: 'user@example.com', ip: '127.0.0.1' },
        action: 'login',
        outcome: 'failure',
        reason: 'Invalid credentials'
      };

      auditLogger.logLogin(event);

      expect(mockLogger.calls[0]!.level).toBe('warn');
      expect(mockLogger.calls[0]!.msg).toBe('AUDIT: USER_LOGIN');
    });
  });

  describe('logAuthorizationDenied', () => {
    it('should always log at WARN level (denied is always a warning)', () => {
      const event: AuditEvent = {
        actor: { userId: 'user-1', ip: '127.0.0.1' },
        action: 'access_admin_panel',
        resource: { type: 'admin_panel' },
        outcome: 'denied',
        reason: 'Insufficient role'
      };

      auditLogger.logAuthorizationDenied(event);

      expect(mockLogger.calls[0]!.level).toBe('warn');
      expect(mockLogger.calls[0]!.msg).toBe('AUDIT: AUTHORIZATION_DENIED');
    });
  });

  describe('logTokenRefresh', () => {
    it('should log a successful token refresh at INFO level', () => {
      const event: AuditEvent = {
        actor: { userId: 'user-1' },
        action: 'refresh_token',
        outcome: 'success'
      };

      auditLogger.logTokenRefresh(event);

      expect(mockLogger.calls[0]!.level).toBe('info');
      expect(mockLogger.calls[0]!.msg).toBe('AUDIT: TOKEN_REFRESH');
    });

    it('should log a denied token refresh at WARN level', () => {
      const event: AuditEvent = {
        actor: {},
        action: 'refresh_token',
        outcome: 'denied',
        reason: 'Token revoked'
      };

      auditLogger.logTokenRefresh(event);

      expect(mockLogger.calls[0]!.level).toBe('warn');
    });
  });

  describe('logPasswordChange', () => {
    it('should log at INFO level for success', () => {
      const event: AuditEvent = {
        actor: { userId: 'user-1' },
        action: 'change_password',
        outcome: 'success'
      };

      auditLogger.logPasswordChange(event);

      expect(mockLogger.calls[0]!.level).toBe('info');
      expect(mockLogger.calls[0]!.msg).toBe('AUDIT: PASSWORD_CHANGE');
    });
  });

  describe('logRoleChange', () => {
    it('should log role change with from/to in metadata', () => {
      const event: AuditEvent & { from: string; to: string } = {
        actor: { userId: 'admin-1', role: 'ADMIN' },
        action: 'change_role',
        resource: { type: 'user', id: 'user-2' },
        outcome: 'success',
        from: 'USER',
        to: 'ADMIN'
      };

      auditLogger.logRoleChange(event);

      expect(mockLogger.calls[0]!.level).toBe('info');
      expect(mockLogger.calls[0]!.msg).toBe('AUDIT: ROLE_CHANGE');
      const meta = mockLogger.calls[0]!.meta as { from: string; to: string };
      expect(meta.from).toBe('USER');
      expect(meta.to).toBe('ADMIN');
    });
  });

  describe('audit metadata', () => {
    it('should include all audit fields in the log metadata', () => {
      const event: AuditEvent = {
        actor: { userId: 'user-1', email: 'user@example.com', ip: '127.0.0.1', userAgent: 'Mozilla' },
        action: 'login',
        resource: { type: 'session', id: 'sess-1' },
        outcome: 'success',
        reason: undefined,
        metadata: { loginMethod: 'password' }
      };

      auditLogger.logLogin(event);

      const meta = mockLogger.calls[0]!.meta as Record<string, unknown>;
      expect(meta.category).toBe('security');
      expect(meta.auditEvent).toBe('USER_LOGIN');
      expect(meta.actor).toEqual(event.actor);
      expect(meta.action).toBe('login');
      expect(meta.resource).toEqual(event.resource);
      expect(meta.outcome).toBe('success');
      expect(meta.loginMethod).toBe('password');
    });
  });
});
