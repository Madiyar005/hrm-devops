#!/usr/bin/env bash
# Сервис апатын модельдеу: ДҚ тоқтатылады -> /health 503 -> қайта қосылады
cd "$(dirname "$0")/.."
PORT=${APP_PORT:-8000}
echo "1) Қалыпты күй:";  curl -s "http://127.0.0.1:$PORT/health"; echo
echo "2) ДҚ тоқтатылуда..."; docker compose stop db
sleep 2
echo "3) Апат кезінде:"; curl -s -w ' HTTP %{http_code}\n' "http://127.0.0.1:$PORT/health"
docker compose logs --tail=5 app | grep -i error
echo "4) Қалпына келтіру..."; docker compose start db; sleep 8
echo "5) Қалпына келген соң:"; curl -s "http://127.0.0.1:$PORT/health"; echo
