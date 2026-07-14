/**
 * ApiResponse.ts
 *
 * Standard response presenter for all HTTP responses.
 *
 * Purpose:
 * - Enforces a consistent response shape across all endpoints
 * - Provides convenience methods for success and error responses
 * - Abstracts Express response object for easier testing
 *
 * Response shape:
 *   { "success": true,  "data": {...} }
 *   { "success": false, "error": { "code": "...", "message": "..." } }
 *
 * SOLID:
 * - Single Responsibility: only formats API responses
 */

import { Response } from 'express';

export interface SuccessResponse<T> {
  success: true;
  data: T;
}

export interface ErrorResponse {
  success: false;
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export class ApiResponse {
  static success<T>(res: Response, data: T, statusCode: number = 200): Response {
    const body: SuccessResponse<T> = { success: true, data };
    return res.status(statusCode).json(body);
  }

  static created<T>(res: Response, data: T): Response {
    return this.success(res, data, 201);
  }

  static noContent(res: Response): Response {
    return res.status(204).send();
  }

  static error(
    res: Response,
    code: string,
    message: string,
    statusCode: number = 500,
    details?: unknown
  ): Response {
    const body: ErrorResponse = {
      success: false,
      error: { code, message, ...(details ? { details } : {}) }
    };
    return res.status(statusCode).json(body);
  }
}
