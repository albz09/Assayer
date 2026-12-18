#!/usr/bin/env bash
set -Eeuo pipefail
cd /opt/assayer-enterprise
docker compose pull
docker compose build
docker compose up -d
