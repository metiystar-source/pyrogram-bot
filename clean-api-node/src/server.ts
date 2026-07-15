/**
 * server.ts
 *
 * Application entry point.
 *
 * Purpose:
 * - Build the Express app
 * - Start the HTTP server on the configured port
 * - Register the GlobalErrorHandler for uncaught exceptions
 * - Handle graceful shutdown (SIGTERM, SIGINT)
 *
 * Startup sequence:
 *   1. Load config (validates env vars, fails fast on missing/invalid)
 *   2. Initialize dependency container (wires all layers)
 *   3. Register GlobalErrorHandler (catches uncaughtException, unhandledRejection)
 *   4. Start HTTP server
 *   5. Log a startup banner with the active configuration
 *
 * Graceful shutdown:
 *   1. Stop accepting new connections (server.close)
 *   2. Wait for in-flight requests to finish (server.close callback)
 *   3. Close DB connections (disconnectPrisma)
 *   4. Exit process
 *
 * SOLID:
 * - Single Responsibility: only manages the HTTP server lifecycle
 */

import { createApp } from './app.js';
import { getContainer } from './container/DependencyContainer.js';
import { GlobalErrorHandler } from './infrastructure/logger/GlobalErrorHandler.js';

async function bootstrap(): Promise<void> {
  // 1. Build the app and initialize dependencies
  const { app } = createApp();
  const container = getContainer();
  const { config, logger } = container;

  // 2. Register the global error handler BEFORE starting the server
  // This catches uncaughtException and unhandledRejection with full logging
  const globalErrorHandler = new GlobalErrorHandler({
    logger,
    onShutdown: async (reason) => {
      logger.info('Global error handler triggered shutdown', {
        category: 'system',
        reason
      });
      await container.shutdown();
    }
  });
  globalErrorHandler.register();

  // 3. Start the HTTP server
  const server = app.listen(config.app.port, config.app.host, () => {
    logger.info('Server started', {
      category: 'app',
      host: config.app.host,
      port: config.app.port,
      env: config.app.env,
      nodeVersion: process.version,
      pid: process.pid
    });
  });

  // 4. Graceful shutdown handler
  let shuttingDown = false;

  const shutdown = async (signal: string) => {
    if (shuttingDown) {
      logger.warn('Shutdown already in progress, forcing exit...', { category: 'system' });
      process.exit(1);
    }

    shuttingDown = true;
    logger.info('Received shutdown signal', { category: 'system', signal });

    // Stop accepting new connections
    server.close(async (err) => {
      if (err) {
        logger.error('Error closing HTTP server', {
          category: 'system',
          error: err
        });
        process.exit(1);
      }

      logger.info('HTTP server closed', { category: 'system' });

      // Close DB connections and other resources
      try {
        await container.shutdown();
        logger.info('Graceful shutdown complete', { category: 'system' });
        process.exit(0);
      } catch (shutdownError) {
        logger.error('Error during shutdown', {
          category: 'system',
          error: shutdownError instanceof Error ? shutdownError : new Error(String(shutdownError))
        });
        process.exit(1);
      }
    });

    // Force exit after the configured timeout if graceful shutdown stalls
    setTimeout(() => {
      logger.error('Graceful shutdown timed out, forcing exit', {
        category: 'system',
        timeoutMs: config.http.shutdownTimeoutMs
      });
      process.exit(1);
    }, config.http.shutdownTimeoutMs).unref();
  };

  // Register signal handlers
  process.on('SIGTERM', () => shutdown('SIGTERM'));
  process.on('SIGINT', () => shutdown('SIGINT'));
}

bootstrap().catch((error) => {
  // Last-resort error handler if bootstrap itself fails
  console.error('Failed to start server:', error);
  process.exit(1);
});
