#!/usr/bin/env bash
# Инфрақұрылым күйін тексеру: контейнерлер, health, ресурстар, қателер
cd "$(dirname "$0")/.."
PORT=$(grep -E '^APP_PORT=' .env 2>/dev/null | cut -d= -f2); PORT=${PORT:-8000}

echo "=== Контейнерлер ==="
docker compose ps
echo; echo "=== /health ==="
curl -s -w '  (HTTP %{http_code}, %{time_total}s)\n' "http://127.0.0.1:${PORT}/health" \
  || echo "қосымша қолжетімсіз"
echo; echo "=== Ресурстар (docker stats) ==="
docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}'
echo; echo "=== Соңғы қателер (ERROR/CRITICAL) ==="
docker compose logs --since 1h app db 2>&1 | grep -Ei 'error|critical|fatal' | tail -20 \
  || echo "қате табылмады"
