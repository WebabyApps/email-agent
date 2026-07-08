#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/home/webaby/email-agent}"

cd "$APP_DIR"

if [ ! -f .env ]; then
  echo "Missing $APP_DIR/.env. Create it from .env.example before deploying." >&2
  exit 1
fi

docker compose -f docker-compose.prod.yml pull --ignore-buildable
docker compose -f docker-compose.prod.yml up -d --build --remove-orphans
docker compose -f docker-compose.prod.yml ps
