#!/usr/bin/env bash
set -Eeuo pipefail

FILE="${1:-}"

if [[ -z "$FILE" || ! -f "$FILE" ]]; then
    echo "Usage: $0 /path/to/backup.sql"
    exit 1
fi

docker exec -i assayer-postgres psql -U assayer -d assayer < "$FILE"
echo "Restore completed."
