#!/usr/bin/env bash
# PostgreSQL SQL-дамп жасау. Cron: 0 2 * * * /path/scripts/backup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .env
KEEP_DAYS=${KEEP_DAYS:-7}
mkdir -p backups
FILE="backups/hrm_$(date +%Y%m%d_%H%M%S).sql.gz"

docker compose exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists \
  | gzip > "$FILE"
gzip -t "$FILE"                      # архив тұтастығын тексеру
echo "Бэкап дайын: $FILE ($(du -h "$FILE" | cut -f1))"
find backups -name 'hrm_*.sql.gz' -mtime +"$KEEP_DAYS" -delete   # ескілерін өшіру
