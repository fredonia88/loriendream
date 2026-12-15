#!/bin/bash
# Restore a dump into the loaded env (dev: .env is auto-loaded below; prod: `set -a; source .env.prod; set +a` first).
# Usage: bash db/restore.sh backups/<file>.dump
set -euo pipefail

file="${1:?usage: db/restore.sh backups/<file>.dump}"
[[ -z "${POSTGRES_SERVER:-}" ]] && { set -a; source .env; set +a; }
host="$POSTGRES_SERVER"
[[ "$host" == "localhost" || "$host" == "127.0.0.1" || "$host" == "db" ]] && host="host.docker.internal"

read -r -p "Restore $file into $POSTGRES_DB on $POSTGRES_SERVER (overwrites existing objects)? [y/N] " ok
[[ "$ok" == "y" ]] || exit 1

docker run --rm -v "$(cd "$(dirname "$file")" && pwd):/backups" \
    -e PGPASSWORD="$POSTGRES_PASSWORD" -e PGSSLMODE="${POSTGRES_SSLMODE:-prefer}" \
    postgres:18 pg_restore --no-owner --no-acl --clean --if-exists \
    -h "$host" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB" "/backups/$(basename "$file")"

echo "Restored $file"
