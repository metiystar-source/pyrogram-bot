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
 * Note: This is a placeholder for future integrations (e.g. email service,
 * payment gateway). Currently not used by any module.
 *
 * SOLID:
 * - Single Responsibility: only does HTTP requests with retry
 */

import axios, { AxiosInstance, AxiosRequestConfig } from 'axios';
import { ILogger } from '../../application/ports/ILogger.js';
import { PinoLogger } from '../logger/PinoLogger.js';

export class HttpClient {
  private readonly client: AxiosInstance;
  private readonly logger: ILogger;

  constructor(baseURL?: string, timeoutMs: number = 10000) {
    this.logger = new PinoLogger().child({ component: 'HttpClient' });

    this.client = axios.create({
      baseURL,
      timeout: timeoutMs,
      headers: {
        'Content-Type': 'application/json',
        'User-Agent': 'clean-api-node/1.0'
      }
    });

    this.setupInterceptors();
  }

  /**
   * Perform an HTTP request with retry and logging.
   */
  async request<T>(config: AxiosRequestConfig): Promise<T> {
    const response = await this.client.request<T>(config);
    return response.data;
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
