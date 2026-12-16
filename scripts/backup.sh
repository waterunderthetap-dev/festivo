#!/usr/bin/env bash
# Ежедневный бэкап: дамп БД + медиа. Запускать на сервере по cron.
#   0 3 * * * /opt/festivo/scripts/backup.sh >> /var/log/festivo-backup.log 2>&1
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_DIR/backups}"
KEEP_DAYS="${KEEP_DAYS:-7}"
STAMP="$(date +%Y-%m-%d_%H-%M)"

mkdir -p "$BACKUP_DIR"
cd "$PROJECT_DIR"

docker compose -f docker-compose.prod.yml exec -T db \
  pg_dump -U festivo -d festivo --clean --if-exists | gzip > "$BACKUP_DIR/db_$STAMP.sql.gz"

docker run --rm -v festivo_media_data:/media:ro -v "$BACKUP_DIR":/backup alpine \
  tar czf "/backup/media_$STAMP.tar.gz" -C /media .

find "$BACKUP_DIR" -type f -mtime "+$KEEP_DAYS" -delete
echo "backup done: $BACKUP_DIR/db_$STAMP.sql.gz"
