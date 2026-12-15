#! /usr/bin/env bash

# Regenerate the frontend API client (frontend/src/client) from the backend's
# OpenAPI spec. Needs the backend running (docker compose watch) on :8000.

set -e
set -x

curl -fsS "${BACKEND_URL:-http://localhost:8000}/openapi.json" -o frontend/openapi.json
cd frontend
npm run generate-client
