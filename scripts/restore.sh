#!/usr/bin/env bash
# Дамптан қалпына келтіру: ./scripts/restore.sh backups/hrm_XXXX.sql.gz
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .env
FILE=${1:-$(ls -t backups/hrm_*.sql.gz 2>/dev/null | head -1)}
[ -f "$FILE" ] || { echo "Бэкап табылмады"; exit 1; }
read -r -p "ДҚ '$POSTGRES_DB' $FILE файлынан қайта жазылады. Жалғастыру? [y/N] " ok
[ "$ok" = "y" ] || exit 0
gunzip -c "$FILE" | docker compose exec -T db psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"
echo "Қалпына келтірілді. Тексеру:"
docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
  -c "SELECT COUNT(*) AS employees FROM employees;"
