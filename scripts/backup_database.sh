#!/usr/bin/env bash
set -Eeuo pipefail

BACKUP_DIR="/opt/assayer-enterprise/backups"
DATE="$(date +%Y-%m-%d_%H-%M-%S)"
BACKUP_FILE="$BACKUP_DIR/database_$DATE.sql"

mkdir -p "$BACKUP_DIR"
docker exec assayer-postgres pg_dump -U assayer assayer > "$BACKUP_FILE"

echo "Backup completed: $BACKUP_FILE"
