/**
 * ValueObject.ts
 *
 * Base abstract class for all domain Value Objects.
 * A Value Object is an object defined by its attributes (not identity).
 *
 * Characteristics:
 * - Immutable (properties are readonly)
 * - Structural equality (two VOs with same props are equal)
 * - Self-validating (throws on invalid input in constructor)
 * - No identity
 *
 * SOLID:
 * - Single Responsibility: handles only value equality and immutability
 */

export abstract class ValueObject<T> {
  protected readonly props: T;

  protected constructor(props: T) {
    this.props = Object.freeze(props);
  }

  /**
   * Two value objects are equal if all their properties match.
   */
  public equals(other?: ValueObject<T>): boolean {
    if (other === null || other === undefined) {
      return false;
    }
    if (other.constructor !== this.constructor) {
      return false;
    }
    return JSON.stringify(this.props) === JSON.stringify(other.props);
  }

  /**
   * Returns a frozen shallow copy of internal props.
   * Subclasses should expose specific getters instead of this.
   */
  public getProperties(): Readonly<T> {
    return this.props;
  }
}
