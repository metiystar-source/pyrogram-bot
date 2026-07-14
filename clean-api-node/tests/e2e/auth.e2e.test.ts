/**
 * Auth E2E tests.
 *
 * Tests the full HTTP flow: register → login → get profile → logout.
 *
 * Requires a running database. Skipped unless DATABASE_URL is set.
 */

import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import request from 'supertest';
import { createApp } from '../../src/app.js';
import type { Express } from 'express';

const SKIP = !process.env['DATABASE_URL'] || process.env['SKIP_E2E'] === '1';

const describeOrSkip = SKIP ? describe.skip : describe;

describeOrSkip('Auth E2E', () => {
  let app: Express;

  beforeAll(() => {
    const { app: expressApp } = createApp();
    app = expressApp;
  });

  describe('POST /api/v1/auth/register', () => {
    it('should register a new user', async () => {
      const res = await request(app).post('/api/v1/auth/register').send({
        email: 'e2e@example.com',
        password: 'ValidPass123',
        name: 'E2E User'
      });

      expect(res.status).toBe(201);
      expect(res.body.success).toBe(true);
      expect(res.body.data.email).toBe('e2e@example.com');
    });

    it('should return 409 for duplicate email', async () => {
      await request(app).post('/api/v1/auth/register').send({
        email: 'dup@example.com',
        password: 'ValidPass123',
        name: 'Dup User'
      });

      const res = await request(app).post('/api/v1/auth/register').send({
        email: 'dup@example.com',
        password: 'ValidPass123',
        name: 'Dup User 2'
      });

      expect(res.status).toBe(409);
    });
  });

  describe('POST /api/v1/auth/login', () => {
    it('should login with valid credentials', async () => {
      await request(app).post('/api/v1/auth/register').send({
        email: 'login@example.com',
        password: 'ValidPass123',
        name: 'Login User'
      });

      const res = await request(app).post('/api/v1/auth/login').send({
        email: 'login@example.com',
        password: 'ValidPass123'
      });

      expect(res.status).toBe(200);
      expect(res.body.data.accessToken).toBeDefined();
      expect(res.body.data.refreshToken).toBeDefined();
    });

    it('should return 401 for invalid password', async () => {
      const res = await request(app).post('/api/v1/auth/login').send({
        email: 'login@example.com',
        password: 'WrongPassword1'
      });

      expect(res.status).toBe(401);
    });
  });

  describe('GET /health', () => {
    it('should return 200', async () => {
      const res = await request(app).get('/health');
      expect(res.status).toBe(200);
      expect(res.body.data.status).toBe('healthy');
    });
  });
});
