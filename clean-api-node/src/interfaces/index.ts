/**
 * Barrel file for the interfaces layer.
 */

// Controllers
export { AuthController } from './http/controllers/AuthController.js';
export { UserController } from './http/controllers/UserController.js';

// Routes
export { createRouter, type RouteDependencies } from './http/routes/index.js';

// Middlewares
export { authMiddleware, type AuthenticatedUser } from './http/middlewares/auth.middleware.js';
export { errorMiddleware } from './http/middlewares/error.middleware.js';
export { validate, type RequestSchema } from './http/middlewares/validate.middleware.js';
export { generalRateLimiter, authRateLimiter } from './http/middlewares/rate-limit.middleware.js';
export { requestLoggerMiddleware } from './http/middlewares/request-logger.middleware.js';

// Presenters
export { ApiResponse, type SuccessResponse, type ErrorResponse } from './http/presenters/ApiResponse.js';

// Schemas
export {
  registerRequestSchema,
  loginRequestSchema,
  refreshTokenRequestSchema,
  logoutRequestSchema
} from './http/schemas/auth.schema.js';
export { updateUserRequestSchema } from './http/schemas/user.schema.js';
