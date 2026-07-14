/**
 * HttpClient.ts
 *
 * Wrapper around Axios with retry, timeout, and logging.
 *
 * Purpose:
 * - Provides a single configured HTTP client for external API calls
 * - Adds resilience (retry, timeout)
 * - Logs requests and responses via ILogger
 *
 * All defaults come from config (env vars) — no hardcoded values.
 *
 * SOLID:
 * - Single Responsibility: only does HTTP requests with retry
 */

import axios, { AxiosInstance, AxiosRequestConfig } from 'axios';
import { ILogger } from '../../application/ports/ILogger.js';
import { PinoLogger } from '../logger/PinoLogger.js';
import { getConfig } from '../config/config.js';

export interface HttpClientOptions {
  readonly baseURL?: string;
  readonly timeoutMs?: number;
  readonly maxRetries?: number;
  readonly userAgent?: string;
}

export class HttpClient {
  private readonly client: AxiosInstance;
  private readonly logger: ILogger;
  private readonly maxRetries: number;

  constructor(options: HttpClientOptions = {}) {
    const config = getConfig();

    const timeoutMs = options.timeoutMs ?? config.httpClient.timeoutMs;
    this.maxRetries = options.maxRetries ?? config.httpClient.maxRetries;
    const userAgent = options.userAgent ?? `${config.app.name}/${config.app.version}`;

    this.logger = new PinoLogger().child({ component: 'HttpClient' });

    this.client = axios.create({
      baseURL: options.baseURL,
      timeout: timeoutMs,
      headers: {
        'Content-Type': 'application/json',
        'User-Agent': userAgent
      }
    });

    this.setupInterceptors();
  }

  /**
   * Perform an HTTP request with retry and logging.
   */
  async request<T>(config: AxiosRequestConfig): Promise<T> {
    let lastError: unknown;
    let attempt = 0;

    while (attempt <= this.maxRetries) {
      try {
        const response = await this.client.request<T>(config);
        return response.data;
      } catch (error) {
        lastError = error;
        attempt++;

        // Don't retry on 4xx (client errors) — only 5xx and network errors
        if (error instanceof Error && 'response' in error) {
          const status = (error as { response?: { status?: number } }).response?.status;
          if (status !== undefined && status >= 400 && status < 500) {
            throw error;
          }
        }

        if (attempt > this.maxRetries) {
          break;
        }

        // Exponential backoff: 100ms, 200ms, 400ms, ...
        const backoffMs = 100 * Math.pow(2, attempt - 1);
        await new Promise((resolve) => setTimeout(resolve, backoffMs));
      }
    }

    throw lastError;
  }

  async get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return this.request<T>({ ...config, method: 'GET', url });
  }

  async post<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
    return this.request<T>({ ...config, method: 'POST', url, data });
  }

  async put<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
    return this.request<T>({ ...config, method: 'PUT', url, data });
  }

  async delete<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return this.request<T>({ ...config, method: 'DELETE', url });
  }

  private setupInterceptors(): void {
    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        this.logger.debug('HTTP request', {
          method: config.method,
          url: config.url
        });
        return config;
      },
      (error) => {
        this.logger.error('HTTP request setup failed', { error: error.message });
        return Promise.reject(error);
      }
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response) => {
        this.logger.debug('HTTP response', {
          status: response.status,
          url: response.config.url
        });
        return response;
      },
      (error) => {
        this.logger.error('HTTP request failed', {
          message: error.message,
          status: error.response?.status,
          url: error.config?.url
        });
        return Promise.reject(error);
      }
    );
  }
}
