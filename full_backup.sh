#!/usr/bin/env bash
set -uo pipefail
STAMP=$(date -u +%Y%m%d-%H%M%S)
DEST=/opt/full-backups/$STAMP
sudo mkdir -p "$DEST" && sudo chown -R "$USER":"$USER" /opt/full-backups
chmod 700 /opt/full-backups "$DEST"
cd /opt/assayer-enterprise

echo "== disk space =="; df -h /opt | tail -1

echo "== container + compose metadata =="
docker ps -a > "$DEST/docker-ps.txt"
docker volume ls > "$DEST/docker-volumes.txt"
docker network ls > "$DEST/docker-networks.txt"
mkdir -p "$DEST/inspect"
for c in $(docker ps -q); do
  n=$(docker inspect -f '{{.Name}}' "$c" | tr -d /)
  docker inspect "$c" > "$DEST/inspect/$n.json"
done
docker compose config > "$DEST/compose-resolved.yml" 2>/dev/null

echo "== databases =="
docker exec assayer-postgres sh -c 'pg_dumpall -U "$POSTGRES_USER"' > "$DEST/postgres-all.sql"
docker exec assayer-redis redis-cli SAVE >/dev/null 2>&1

echo "== project files, configs, scripts =="
tar -czf "$DEST/project.tar.gz" \
  --exclude=node_modules --exclude=backups --exclude=.git \
  -C /opt assayer-enterprise
crontab -l > "$DEST/crontab-assayer.txt" 2>/dev/null
sudo cp -a /etc/cloudflared "$DEST/etc-cloudflared" 2>/dev/null
sudo cp -a /home/assayer/.cloudflared "$DEST/home-cloudflared" 2>/dev/null
sudo cp -a /etc/nginx "$DEST/etc-nginx" 2>/dev/null
sudo cp -a /etc/cron.d "$DEST/etc-cron.d" 2>/dev/null
systemctl list-units --type=service --state=running > "$DEST/host-services.txt"

echo "== docker volumes (Postgres excluded; dump above) =="
mkdir -p "$DEST/volumes"
for v in $(docker volume ls -q | grep -v -i postgres); do
  sudo tar -czf "$DEST/volumes/$v.tar.gz" -C /var/lib/docker/volumes "$v" 2>/dev/null
done

echo "== images =="
docker save $(docker ps --format '{{.Image}}' | sort -u) | gzip > "$DEST/images.tar.gz"

sudo chown -R "$USER":"$USER" "$DEST"
chmod -R go-rwx "$DEST"
( cd "$DEST" && find . -type f -exec sha256sum {} + > SHA256SUMS )
echo "== done =="; du -sh "$DEST"; ls -la "$DEST"
