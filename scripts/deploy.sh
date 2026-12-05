#!/usr/bin/env bash
# HRM жүйесін орналастыру: git pull -> build -> up -> health-check
set -euo pipefail
cd "$(dirname "$0")/.."

log() { echo "[$(date '+%F %T')] $*"; }

[ -f .env ] || { log "ҚАТЕ: .env жоқ. cp .env.example .env жасаңыз"; exit 1; }
# shellcheck disable=SC1091
source .env

if [ -d .git ] && [ "${SKIP_PULL:-0}" != "1" ]; then
  log "Соңғы код алынуда..."; git pull --ff-only
fi

log "Бейне құрастырылуда..."
docker compose build
log "Контейнерлер іске қосылуда..."
docker compose up -d

log "Денсаулық тексерілуде..."
for i in $(seq 1 20); do
  if curl -fs "http://127.0.0.1:${APP_PORT:-8000}/health" >/dev/null; then
    log "OK: қосымша жұмыс істеп тұр (http://127.0.0.1:${APP_PORT:-8000})"
    docker compose ps
    exit 0
  fi
  sleep 3
done
log "ҚАТЕ: қосымша жауап бермеді"; docker compose logs --tail=50 app; exit 1
