/**
 * UserLoggedIn.ts
 *
 * Domain event emitted when a user successfully authenticates.
 *
 * Subscribers can:
 * - Log security audit entries
 * - Update "last seen" projections
 * - Trigger anomaly detection (unusual location/time)
 */

import { DomainEvent } from './base/DomainEvent.js';
import { randomUUID } from 'node:crypto';

export class UserLoggedIn implements DomainEvent {
  public readonly eventId: string;
  public readonly eventType = 'UserLoggedIn';
  public readonly occurredOn: Date;
  public readonly aggregateId: string;
  public readonly aggregateVersion?: number;
  public readonly loginAt: Date;
  public readonly ip?: string;
  public readonly userAgent?: string;

  constructor(props: {
    userId: string;
    loginAt?: Date;
    ip?: string;
    userAgent?: string;
    version?: number;
    occurredOn?: Date;
  }) {
    this.eventId = randomUUID();
    this.occurredOn = props.occurredOn ?? new Date();
    this.aggregateId = props.userId;
    this.aggregateVersion = props.version;
    this.loginAt = props.loginAt ?? new Date();
    this.ip = props.ip;
    this.userAgent = props.userAgent;
  }
}
