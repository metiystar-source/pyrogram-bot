/**
 * InMemoryEventDispatcher.ts
 *
 * In-memory implementation of IEventDispatcher.
 *
 * Purpose:
 * - Simple pub/sub for development and testing
 * - Synchronous dispatch (handlers are awaited in order)
 * - Can be replaced with Redis/RabbitMQ in production without touching use cases
 *
 * SOLID:
 * - Dependency Inversion: implements the application port IEventDispatcher
 * - Open/Closed: new handler types can subscribe without modifying this class
 */

import { DomainEvent } from '../../domain/events/base/DomainEvent.js';
import {
  IEventDispatcher,
  EventHandler
} from '../../application/ports/IEventDispatcher.js';
import { ILogger } from '../../application/ports/ILogger.js';

export class InMemoryEventDispatcher implements IEventDispatcher {
  private readonly handlers = new Map<string, EventHandler[]>();
  private readonly logger: ILogger;

  constructor(logger: ILogger) {
    this.logger = logger;
  }

  async dispatch(event: DomainEvent): Promise<void> {
    const handlers = this.handlers.get(event.eventType) ?? [];

    this.logger.debug('Dispatching event', {
      eventType: event.eventType,
      handlerCount: handlers.length
    });

    for (const handler of handlers) {
      try {
        await handler(event);
      } catch (error) {
        this.logger.error('Event handler failed', {
          eventType: event.eventType,
          error: error instanceof Error ? error : new Error(String(error))
        });
      }
    }
  }

  async dispatchMany(events: DomainEvent[]): Promise<void> {
    for (const event of events) {
      await this.dispatch(event);
    }
  }

  subscribe<T extends DomainEvent>(eventType: string, handler: EventHandler<T>): void {
    const existing = this.handlers.get(eventType) ?? [];
    this.handlers.set(eventType, [...existing, handler as EventHandler]);

    this.logger.debug('Subscribed handler', { eventType });
  }
}
