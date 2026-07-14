/**
 * app.ts
 *
 * Express application factory.
 *
 * Purpose:
 * - Builds the Express app with all middlewares and routes
 * - Does NOT call listen() — that's server.ts's job
 * - Exports the configured app for testing and server.ts
 *
 * Middleware order (important):
 *   1. trust proxy (for Railway/Heroku-style reverse proxies)
 *   2. helmet (security headers)
 *   3. cors (configured origins)
 *   4. compression (gzip)
 *   5. body parsers (json, urlencoded)
 *   6. request logger
 *   7. routes
 *   8. error handler (always last)
 *
 * SOLID:
 * - Single Responsibility: only builds the Express app
 */

import express, { Express } from 'express';
import helmet from 'helmet';
import cors from 'cors';
import compression from 'compression';

import { initializeContainer } from './container/DependencyContainer.js';
import { createRouter } from './interfaces/http/routes/index.js';
import { errorMiddleware } from './interfaces/http/middlewares/error.middleware.js';
import { requestLoggerMiddleware } from './interfaces/http/middlewares/request-logger.middleware.js';

export function createApp(): { app: Express } {
  const container = initializeContainer();
  const { config, logger } = container;

  const app = express();

  // 1. Trust proxy (Railway, Heroku, nginx, etc.)
  app.set('trust proxy', 1);

  // 2. Security headers
  app.use(helmet());

  // 3. CORS
  app.use(
    cors({
      origin: config.cors.origins,
      methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],
      allowedHeaders: ['Content-Type', 'Authorization'],
      credentials: true,
      maxAge: 86400
    })
  );

  // 4. Compression
  app.use(compression());

  // 5. Body parsers
  app.use(express.json({ limit: '1mb' }));
  app.use(express.urlencoded({ extended: true, limit: '1mb' }));

  // 6. Request logger
  app.use(requestLoggerMiddleware(logger));

  // 7. Routes
  app.use(
    createRouter({
      authController: container.authController,
      userController: container.userController,
      tokenService: container.tokenService
    })
  );

  // 8. Error handler (must be last)
  app.use(errorMiddleware(logger));

  return { app };
}
