#!/bin/bash
# Dump the db for the loaded env (dev: .env is auto-loaded below; prod: `set -a; source .env.prod; set +a` first).
# Usage: bash db/backup.sh
set -euo pipefail

[[ -z "${POSTGRES_SERVER:-}" ]] && { set -a; source .env; set +a; }
host="$POSTGRES_SERVER"
# local container is published on the host's 5432
[[ "$host" == "localhost" || "$host" == "127.0.0.1" || "$host" == "db" ]] && host="host.docker.internal"

mkdir -p backups
label=$([[ "$POSTGRES_SERVER" == *neon.tech* ]] && echo prod || echo dev)
out="loriendream_${label}_$(date +%F_%H%M%S).dump"

docker run --rm -v "$PWD/backups:/backups" \
    -e PGPASSWORD="$POSTGRES_PASSWORD" -e PGSSLMODE="${POSTGRES_SSLMODE:-prefer}" \
    postgres:18 pg_dump -Fc -h "$host" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f "/backups/$out"

echo "Wrote backups/$out"
