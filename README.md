# loriendream

Django site ([loriendream.com](https://loriendream.com)) hosted on [Fly.io](https://fly.io) with [Neon](https://neon.tech) Postgres. Locally, the same Docker image runs against a `postgres:18` container.

## Environments

| env | file | database |
|---|---|---|
| `dev` | `.env` | local `postgres:18` container |
| `prod` | `.env.prod` | Neon (`POSTGRES_SSLMODE=require`) |

Both files live at the repo root and are gitignored. Each needs:

 - DJANGO_SECRET_KEY, DJANGO_DEBUG
 - DJANGO_EMAIL_HOST, DJANGO_EMAIL_PORT, DJANGO_EMAIL_USE_TLS, DJANGO_EMAIL_HOST_USER, DJANGO_EMAIL_HOST_PASSWORD, DJANGO_EMAIL_RECIPIENT
 - DJANGO_RECAPTCHA_PUBLIC_KEY, DJANGO_RECAPTCHA_PRIVATE_KEY
 - BLS_REGISTRATION_KEY
 - POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_SERVER, POSTGRES_PORT
 - POSTGRES_SSLMODE (`prod` only)
 - Optional: DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS (comma-separated)

`.env` loads automatically: Docker Compose reads it, and Django loads it at startup. `.env.prod` is only loaded on purpose. Use a subshell so prod values don't stay in your shell:

```
(set -a; source .env.prod; set +a; <command>)
```

## Run locally (docker)

```
docker compose up --build
docker compose exec web python manage.py migrate
docker compose exec web python scripts/cpi_index_by_year.py --write-db
docker compose exec web python scripts/median_income_by_age_constant_dollars.py
```

The site runs at http://localhost:8000.

## Run locally (no docker for Django)

```
python3.14 -m venv venvs/loriendream
source venvs/loriendream/bin/activate
pip install -e ".[etl]"
docker compose up -d db
cd loriendream && python manage.py migrate && python manage.py runserver
```

## ETL (yearly)

BLS data changes once a year. To update it:

1. Download the CPI Excel file to `loriendream/data/r-cpi-u-rs-allitems.xlsx` (see `loriendream/scripts/cpi_index_by_year.py`).
2. Run `--process-data`, which writes `loriendream/data/cpi_index_by_year.csv`. Commit both files.
3. Load prod:

```
cd loriendream
(set -a; source ../.env.prod; set +a
 python scripts/cpi_index_by_year.py --write-db
 python scripts/median_income_by_age_constant_dollars.py)
```

## Deploy (Fly.io)

First time:

```
fly launch --no-deploy        # keep the existing fly.toml
fly secrets import < .env.prod
fly certs add loriendream.com && fly certs add www.loriendream.com
```

Every deploy:

```
fly deploy
```

`fly deploy` runs `python manage.py migrate` before releasing. Machines stop when idle and start on the next request.

## Backup / restore

```
bash db/backup.sh                                              # dev (reads .env)
(set -a; source .env.prod; set +a; bash db/backup.sh)          # prod
bash db/restore.sh backups/<file>.dump                         # restores into dev
```

Both scripts run `pg_dump`/`pg_restore` through a `postgres:18` container, so you don't need Postgres installed locally. To test a risky schema change, create a temporary Neon branch, point `POSTGRES_SERVER` at it, and delete the branch afterward.
