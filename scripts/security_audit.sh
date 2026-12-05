#!/usr/bin/env bash
# DevSecOps базалық аудиті
cd "$(dirname "$0")/.."
ok()  { echo "  [OK]   $*"; }
bad() { echo "  [FAIL] $*"; FAIL=1; }
FAIL=0

echo "1. Құпиялар"
git check-ignore -q .env 2>/dev/null && ok ".env .gitignore-да" || bad ".env .gitignore-да жоқ"
git ls-files --error-unmatch .env >/dev/null 2>&1 && bad ".env Git-ке түскен!" || ok ".env репозиторийде жоқ"
grep -q change_me .env 2>/dev/null && bad ".env-те әдепкі пароль" || ok "Пароль өзгертілген"

echo "2. Контейнер пайдаланушылары"
for c in $(docker compose ps -q app); do
  u=$(docker exec "$c" id -u)
  [ "$u" != "0" ] && ok "app uid=$u (non-root)" || bad "app root ретінде жұмыс істейді"
done

echo "3. Ашық порттар"
docker compose ps --format '{{.Service}}: {{.Ports}}'
docker compose port db 5432 >/dev/null 2>&1 && bad "ДҚ порты сыртқа ашық" || ok "ДҚ порты сыртқа ашылмаған"
ss -tlnp 2>/dev/null | grep -E ':(8000|5432)\s' || true

echo "4. Ресурс шектеулері"
mem=$(docker inspect -f '{{.HostConfig.Memory}}' $(docker compose ps -q app) 2>/dev/null)
[ "${mem:-0}" -gt 0 ] && ok "Жады шектеуі: $((mem/1024/1024))MB" || bad "Жады шектелмеген"

[ $FAIL -eq 0 ] && echo "Аудит сәтті өтті" || { echo "Ескертулер бар"; exit 1; }
