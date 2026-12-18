#!/usr/bin/env bash
set -Eeuo pipefail
cd /opt/assayer-enterprise
DATE="$(date +%Y-%m-%d_%H-%M-%S)"
tar -czf "backups/legal-library_$DATE.tar.gz" -C storage legal-library
find backups -name 'legal-library_*.tar.gz' -mtime +14 -delete
find backups -name 'database_*.sql' -mtime +14 -delete
echo "Library backup completed: legal-library_$DATE.tar.gz"
