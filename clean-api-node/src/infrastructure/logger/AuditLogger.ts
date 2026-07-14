/**
 * AuditLogger.ts
 *
 * Specialized logger for security-relevant events.
 *
 * Purpose:
 * - Logs authentication, authorization, and security events
 * - Uses a dedicated 'security' category for filtering
 * - Captures contextual info (user, IP, action, outcome)
 * - Suitable for compliance (audit trail) and anomaly detection
 *
 * SOLID:
 * - Single Responsibility: only logs security events
 * - Interface Segregation: separate from general logging
 */

import type { ILogger } from '../../application/ports/ILogger.js';
import { LoggerFactory } from './LoggerFactory.js';

export type AuditOutcome = 'success' | 'failure' | 'denied';

export interface AuditEvent {
  /** The actor performing the action */
  actor: {
    userId?: string;
    email?: string;
    role?: string;
    ip?: string;
    userAgent?: string;
  };

  /** The action being performed */
  action: string;

  /** The resource being acted upon */
  resource?: {
    type: string;
    id?: string;
  };

  /** Outcome of the action */
  outcome: AuditOutcome;

  /** Reason (especially for failures/denials) */
  reason?: string;

  /** Additional metadata */
  metadata?: Record<string, unknown>;
}

/**
 * Audit logger for security events.
 * Logs are emitted at WARN level (for failures) or INFO level (for successes),
 * making them easy to filter and alert on.
 */
export class AuditLogger {
  private readonly logger: ILogger;

  constructor(logger?: ILogger) {
    this.logger = logger ?? LoggerFactory.security();
  }

  /**
   * Log a user registration event.
   */
  logRegistration(event: AuditEvent): void {
    this.log('USER_REGISTERED', event);
  }

  /**
   * Log a user login event.
   */
  logLogin(event: AuditEvent): void {
    this.log('USER_LOGIN', event);
  }

  /**
   * Log a user logout event.
   */
  logLogout(event: AuditEvent): void {
    this.log('USER_LOGOUT', event);
  }

  /**
   * Log a token refresh event.
   */
  logTokenRefresh(event: AuditEvent): void {
    this.log('TOKEN_REFRESH', event);
  }

  /**
   * Log an authorization failure (e.g. user tried to access another user's resource).
   */
  logAuthorizationDenied(event: AuditEvent): void {
    this.log('AUTHORIZATION_DENIED', event);
  }

  /**
   * Log a password change event.
   */
  logPasswordChange(event: AuditEvent): void {
    this.log('PASSWORD_CHANGE', event);
  }

  /**
   * Log a role change event (admin action).
   */
  logRoleChange(event: AuditEvent & { from: string; to: string }): void {
    this.log('ROLE_CHANGE', { ...event, metadata: { ...event.metadata, from: event.from, to: event.to } });
  }

  /**
   * Log a generic audit event.
   */
  log(eventType: string, event: AuditEvent): void {
    const meta = {
      category: 'security' as const,
      auditEvent: eventType,
      actor: event.actor,
      action: event.action,
      resource: event.resource,
      outcome: event.outcome,
      reason: event.reason,
      ...event.metadata
    };

    if (event.outcome === 'success') {
      this.logger.info(`AUDIT: ${eventType}`, meta);
    } else {
      this.logger.warn(`AUDIT: ${eventType}`, meta);
    }
  }
}
