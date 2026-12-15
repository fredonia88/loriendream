#!/bin/bash
# Usage: source get_secrets.sh --env=dev|prod
# dev  -> portfolio/_dev.env  (local postgres container)
# prod -> portfolio/_prod.env (Neon; also the source for `fly secrets import`)

case "$1" in
    --env=dev|--env=prod) env="${1#*=}" ;;
    *) echo "Error: '--env=dev|prod' argument is required."; return 1 2>/dev/null || exit 1 ;;
esac

export DJANGO_ENV=$env
set -a
source "portfolio/_${env}.env"
set +a
