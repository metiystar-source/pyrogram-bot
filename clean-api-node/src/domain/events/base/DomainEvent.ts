/**
 * DomainEvent.ts
 *
 * Base interface for all domain events.
 * A Domain Event represents something meaningful that happened in the domain.
 *
 * Events are immutable records. They are dispatched by the aggregate root
 * after a state change, and handled by subscribers in the application layer.
 *
 * SOLID:
 * - Open/Closed: new event types can be added without modifying existing ones
 * - Interface Segregation: only essential event metadata is in the base
 */

export interface DomainEvent {
  /** Unique identifier for this event instance */
  readonly eventId: string;

  /** Type of the event (used for routing to handlers) */
  readonly eventType: string;

  /** When the event occurred (wall-clock) */
  readonly occurredOn: Date;

  /** ID of the aggregate that emitted this event */
  readonly aggregateId: string;

  /** Optional: version of the aggregate at emission time */
  readonly aggregateVersion?: number;
}
