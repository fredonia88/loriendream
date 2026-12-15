#!/bin/bash
# Dump the db in the current env (run `source get_secrets.sh --env=...` first).
# Usage: bash db/backup.sh
set -euo pipefail

: "${POSTGRES_SERVER:?run source get_secrets.sh first}"
host="$POSTGRES_SERVER"
# local container is published on the host's 5432
[[ "$host" == "localhost" || "$host" == "127.0.0.1" || "$host" == "db" ]] && host="host.docker.internal"

mkdir -p backups
out="portfolio_${DJANGO_ENV:-unknown}_$(date +%F_%H%M%S).dump"

docker run --rm -v "$PWD/backups:/backups" \
    -e PGPASSWORD="$POSTGRES_PASSWORD" -e PGSSLMODE="${POSTGRES_SSLMODE:-prefer}" \
    postgres:17 pg_dump -Fc -h "$host" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f "/backups/$out"

echo "Wrote backups/$out"
