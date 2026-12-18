#!/usr/bin/env bash
set -Eeuo pipefail
docker exec -it assayer-api python create_admin.py
