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
 * All values come from config — NO hardcoded values.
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

// HTTP method constants (not config, just a static list of allowed verbs)
const ALLOWED_METHODS = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'] as const;
const ALLOWED_HEADERS = ['Content-Type', 'Authorization'] as const;
const CORS_PREFLIGHT_MAX_AGE_SECONDS = 86400;

export function createApp(): { app: Express } {
  const container = initializeContainer();
  const { config, logger } = container;

  const app = express();

  // 1. Trust proxy (Railway, Heroku, nginx, etc.) — configured via env
  if (config.rateLimit.trustProxy) {
    app.set('trust proxy', config.http.trustProxyHops);
  }

  // 2. Security headers — conditionally enabled via env
  if (config.helmet.enabled) {
    app.use(helmet());
  }

  // 3. CORS — origins, credentials from env
  app.use(
    cors({
      origin: config.cors.allowAll ? true : config.cors.origins,
      methods: [...ALLOWED_METHODS],
      allowedHeaders: [...ALLOWED_HEADERS],
      credentials: config.cors.credentials,
      maxAge: CORS_PREFLIGHT_MAX_AGE_SECONDS
    })
  );

  // 4. Compression — conditionally enabled, threshold from env
  if (config.compression.enabled) {
    app.use(
      compression({
        threshold: config.compression.threshold
      })
    );
  }

  // 5. Body parsers — limits from env
  app.use(express.json({ limit: config.http.bodyLimitJson }));
  app.use(express.urlencoded({ extended: true, limit: config.http.bodyLimitUrlencoded }));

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
