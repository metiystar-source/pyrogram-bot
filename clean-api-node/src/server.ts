/**
 * server.ts
 *
 * Application entry point.
 *
 * Purpose:
 * - Build the Express app
 * - Start the HTTP server on the configured port
 * - Handle graceful shutdown (SIGTERM, SIGINT)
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

async function bootstrap(): Promise<void> {
  const { app } = createApp();
  const container = getContainer();
  const { config, logger } = container;

  const server = app.listen(config.app.port, config.app.host, () => {
    logger.info(`🚀 Server listening on http://${config.app.host}:${config.app.port}`, {
      env: config.app.env,
      port: config.app.port
    });
  });

  // Graceful shutdown
  let shuttingDown = false;

  const shutdown = async (signal: string) => {
    if (shuttingDown) {
      logger.warn('Shutdown already in progress, forcing exit...');
      process.exit(1);
    }

    shuttingDown = true;
    logger.info(`Received ${signal}, shutting down gracefully...`);

    // 1. Stop accepting new connections
    server.close(async (err) => {
      if (err) {
        logger.error('Error closing HTTP server', { error: err.message });
        process.exit(1);
      }

      logger.info('HTTP server closed.');

      // 2. Close DB connections and other resources
      try {
        await container.shutdown();
        logger.info('Graceful shutdown complete. Goodbye!');
        process.exit(0);
      } catch (shutdownError) {
        logger.error('Error during shutdown', {
          error: shutdownError instanceof Error ? shutdownError.message : String(shutdownError)
        });
        process.exit(1);
      }
    });

    // Force exit after the configured timeout if graceful shutdown stalls
    setTimeout(() => {
      logger.error('Graceful shutdown timed out, forcing exit.', {
        timeoutMs: config.http.shutdownTimeoutMs
      });
      process.exit(1);
    }, config.http.shutdownTimeoutMs).unref();
  };

  // Register signal handlers
  process.on('SIGTERM', () => shutdown('SIGTERM'));
  process.on('SIGINT', () => shutdown('SIGINT'));

  // Catch uncaught errors (last resort)
  process.on('uncaughtException', (error: Error) => {
    logger.fatal('Uncaught exception', {
      message: error.message,
      stack: error.stack
    });
    shutdown('uncaughtException');
  });

  process.on('unhandledRejection', (reason: unknown) => {
    logger.fatal('Unhandled promise rejection', {
      reason: reason instanceof Error ? reason.message : String(reason)
    });
    shutdown('unhandledRejection');
  });
}

bootstrap().catch((error) => {
  console.error('❌ Failed to start server:', error);
  process.exit(1);
});
