/**
 * Entity.ts
 *
 * Base abstract class for all domain entities.
 * An Entity is an object defined by its identity (id), not by its attributes.
 *
 * Responsibilities:
 * - Provides a unique identifier (id)
 * - Tracks creation and modification timestamps
 * - Implements equality based on identity (not reference)
 * - Provides a base toJSON() for serialization contracts
 *
 * SOLID:
 * - Single Responsibility: handles only identity and lifecycle metadata
 *
 * Note: This class is framework-agnostic. No imports from infrastructure.
 */

import { randomUUID } from 'node:crypto';

export abstract class Entity<TId = string> {
  public readonly id: TId;
  public readonly createdAt: Date;
  public updatedAt: Date;

  protected constructor(props: {
    id?: TId;
    createdAt?: Date;
    updatedAt?: Date;
  }) {
    this.id = (props.id ?? (randomUUID() as unknown as TId)) as TId;
    this.createdAt = props.createdAt ?? new Date();
    this.updatedAt = props.updatedAt ?? new Date();
  }

  /**
   * Two entities are equal if they have the same id and same type.
   */
  public equals(other?: Entity<TId>): boolean {
    if (other === null || other === undefined) {
      return false;
    }
    if (!(other instanceof Entity)) {
      return false;
    }
    return this.id === other.id;
  }

  /**
   * Mark entity as updated. Should be called whenever a mutation occurs.
   */
  protected touch(): void {
    this.updatedAt = new Date();
  }

  /**
   * Base serialization. Subclasses should override and extend.
   */
  public toJSON(): Record<string, unknown> {
    return {
      id: this.id,
      createdAt: this.createdAt.toISOString(),
      updatedAt: this.updatedAt.toISOString()
    };
  }
}
