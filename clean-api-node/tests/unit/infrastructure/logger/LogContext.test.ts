/**
 * LogContext unit tests.
 *
 * Verifies that AsyncLocalStorage correctly propagates context
 * across async boundaries (await, Promise.then).
 */

import { describe, it, expect } from 'vitest';
import { logContext } from '../../../../src/infrastructure/logger/LogContext.js';

describe('LogContext', () => {
  describe('run', () => {
    it('should provide context inside run callback', () => {
      logContext.run({ requestId: 'req-123' }, () => {
        const ctx = logContext.get();
        expect(ctx.requestId).toBe('req-123');
      });
    });

    it('should clear context after run callback completes', () => {
      logContext.run({ requestId: 'req-123' }, () => {
        // inside
      });

      // outside
      expect(logContext.isActive()).toBe(false);
      expect(logContext.get().requestId).toBeUndefined();
    });

    it('should propagate context across async boundaries', async () => {
      await logContext.run({ requestId: 'req-async' }, async () => {
        // Simulate an async operation
        await new Promise((resolve) => setTimeout(resolve, 10));

        // Context should still be available after await
        const ctx = logContext.get();
        expect(ctx.requestId).toBe('req-async');
      });
    });

    it('should propagate context across multiple awaits', async () => {
      await logContext.run({ requestId: 'req-multi', userId: 'user-1' }, async () => {
        await new Promise((resolve) => setTimeout(resolve, 5));
        expect(logContext.get().requestId).toBe('req-multi');

        await new Promise((resolve) => setTimeout(resolve, 5));
        expect(logContext.get().userId).toBe('user-1');

        await new Promise((resolve) => setTimeout(resolve, 5));
        expect(logContext.get().requestId).toBe('req-multi');
      });
    });

    it('should isolate contexts in concurrent runs', async () => {
      const results: string[] = [];

      const run1 = logContext.run({ requestId: 'r1' }, async () => {
        await new Promise((resolve) => setTimeout(resolve, 20));
        return logContext.get().requestId;
      });

      const run2 = logContext.run({ requestId: 'r2' }, async () => {
        await new Promise((resolve) => setTimeout(resolve, 10));
        return logContext.get().requestId;
      });

      const [r1, r2] = await Promise.all([run1, run2]);
      results.push(r1!, r2!);

      expect(results).toContain('r1');
      expect(results).toContain('r2');
      expect(results).not.toContain(undefined);
    });
  });

  describe('update', () => {
    it('should update context fields', () => {
      logContext.run({ requestId: 'req-1' }, () => {
        logContext.update({ userId: 'user-99' });

        const ctx = logContext.get();
        expect(ctx.requestId).toBe('req-1');
        expect(ctx.userId).toBe('user-99');
      });
    });

    it('should be a no-op outside of run()', () => {
      expect(() => logContext.update({ userId: 'x' })).not.toThrow();
      expect(logContext.get().userId).toBeUndefined();
    });
  });

  describe('isActive', () => {
    it('should return false outside of run()', () => {
      expect(logContext.isActive()).toBe(false);
    });

    it('should return true inside run()', () => {
      logContext.run({ requestId: 'x' }, () => {
        expect(logContext.isActive()).toBe(true);
      });
    });
  });

  describe('toMetadata', () => {
    it('should convert context to LogMetadata', () => {
      logContext.run(
        { requestId: 'req-1', userId: 'user-1', traceId: 'trace-1' },
        () => {
          const meta = logContext.toMetadata();
          expect(meta.requestId).toBe('req-1');
          expect(meta.userId).toBe('user-1');
          expect(meta.traceId).toBe('trace-1');
        }
      );
    });

    it('should return empty metadata outside of run()', () => {
      const meta = logContext.toMetadata();
      expect(meta.requestId).toBeUndefined();
      expect(meta.userId).toBeUndefined();
    });
  });
});
