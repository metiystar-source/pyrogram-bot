/**
 * IEventDispatcher.ts
 *
 * Application port for publishing domain events.
 *
 * Purpose:
 * - Decouples use cases from the event delivery mechanism
 * - In dev/test: InMemoryEventDispatcher
 * - In production: could be Redis Pub/Sub, RabbitMQ, Kafka, etc.
 *
 * SOLID:
 * - Dependency Inversion: application defines, infrastructure implements
 * - Open/Closed: new dispatcher implementations don't affect use cases
 */

import { DomainEvent } from '../../domain/events/base/DomainEvent.js';

export type EventHandler<T extends DomainEvent = DomainEvent> = (event: T) => Promise<void>;

export interface IEventDispatcher {
  /**
   * Publish one or more domain events.
   * Implementations may dispatch synchronously or asynchronously.
   */
  dispatch(event: DomainEvent): Promise<void>;

  /**
   * Dispatch multiple events in order.
   */
  dispatchMany(events: DomainEvent[]): Promise<void>;

  /**
   * Subscribe a handler for a specific event type.
   * @param eventType - the `eventType` field of the event
   * @param handler - async function called when the event is dispatched
   */
  subscribe<T extends DomainEvent>(eventType: string, handler: EventHandler<T>): void;
}
