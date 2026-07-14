#!/bin/bash
# Deployment script for Clean Architecture API
# Usage: ./scripts/deploy.sh [environment]

set -euo pipefail

ENVIRONMENT="${1:-production}"
 echo "🚀 Deploying Clean Architecture API to ${ENVIRONMENT}..."

# Step 1: Install dependencies
echo "📦 Installing dependencies..."
npm ci

# Step 2: Run linting
echo "🔍 Running linter..."
npm run lint

# Step 3: Run tests
echo "🧪 Running tests..."
npm test

# Step 4: Build
echo "🏗️ Building project..."
npm run build

# Step 5: Run migrations
echo "🗄️ Running database migrations..."
npm run migrate:deploy

# Step 6: Start server (or trigger Railway deploy)
if [[ "${ENVIRONMENT}" == "production" ]]; then
  echo "✅ Build complete. Starting production server..."
  npm start
else
  echo "✅ Build complete for ${ENVIRONMENT}."
fi
