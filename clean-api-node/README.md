# Clean Architecture Node.js API

Production-ready Node.js + TypeScript REST API built with Clean Architecture and SOLID principles.

## 🏗️ Architecture

```
┌─────────────────────────────────────┐
│  Interfaces (HTTP, Workers)         │
├─────────────────────────────────────┤
│  Infrastructure (DB, JWT, Logger)   │
├─────────────────────────────────────┤
│  Application (Use Cases, DTOs)      │
├─────────────────────────────────────┤
│  Domain (Entities, Value Objects)   │
└─────────────────────────────────────┘
```

Dependency direction: outer → inner. Inner layers know nothing about outer ones.

## 🚀 Quick Start

### Local development with Docker

```bash
cp .env.example .env
docker-compose up -d
npm install
npm run dev
```

### Production build

```bash
npm run build
npm start
```

## 📜 Scripts

| Script | Description |
|--------|-------------|
| `npm run dev` | Start in development with hot reload |
| `npm run build` | Compile TypeScript to `dist/` |
| `npm start` | Run compiled production build |
| `npm test` | Run unit tests |
| `npm run test:e2e` | Run end-to-end tests |
| `npm run lint` | Lint with ESLint |
| `npm run format` | Format with Prettier |
| `npm run migrate` | Run Prisma migrations |
| `npm run migrate:deploy` | Deploy migrations (production) |
| `npm run seed` | Seed database |
| `npm run docker:build` | Build Docker image |
| `npm run docker:up` | Start docker-compose stack |

## 🧪 Testing

- **Unit tests**: `tests/unit/` - domain, application, infrastructure
- **Integration tests**: `tests/integration/` - repositories with real DB
- **E2E tests**: `tests/e2e/` - full HTTP flow

## 🚢 Railway Deployment

1. Connect repository to Railway
2. Add PostgreSQL plugin (auto-injects `DATABASE_URL`)
3. Set environment variables (see `.env.example`)
4. Railway auto-detects `railway.json` and builds

## 📂 Project Structure

See `ARCHITECTURE.md` (in chat) for full folder structure and file responsibilities.
