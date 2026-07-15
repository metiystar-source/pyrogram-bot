/**
 * UserRegistered.ts
 *
 * Domain event emitted when a new user is successfully registered.
 *
 * Subscribers (in application/infrastructure layer) can:
 * - Send a welcome email
 * - Provision default resources for the user
 * - Sync to analytics
 *
 * The User entity emits this event; it does not know who will handle it.
 */

import { DomainEvent } from './base/DomainEvent.js';
import { randomUUID } from 'node:crypto';

export class UserRegistered implements DomainEvent {
  public readonly eventId: string;
  public readonly eventType = 'UserRegistered';
  public readonly occurredOn: Date;
  public readonly aggregateId: string;
  public readonly aggregateVersion: number;
  public readonly email: string;
  public readonly name: string;

  constructor(props: {
    userId: string;
    email: string;
    name: string;
    version?: number;
    occurredOn?: Date;
  }) {
    this.eventId = randomUUID();
    this.occurredOn = props.occurredOn ?? new Date();
    this.aggregateId = props.userId;
    this.aggregateVersion = props.version ?? 1;
    this.email = props.email;
    this.name = props.name;
  }
}
