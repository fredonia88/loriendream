# Portfolio

Django site hosted on [Fly.io](https://fly.io) with [Neon](https://neon.tech) Postgres. Locally, the same Docker image runs against a `postgres:17` container.

## Environments

| env | file | database |
|---|---|---|
| `dev` | `portfolio/_dev.env` | local `postgres:17` container |
| `prod` | `portfolio/_prod.env` | Neon (`POSTGRES_SSLMODE=require`) |

Both files are gitignored. Each needs:

 - DJANGO_SECRET_KEY, DJANGO_DEBUG
 - DJANGO_EMAIL_HOST, DJANGO_EMAIL_PORT, DJANGO_EMAIL_USE_TLS, DJANGO_EMAIL_HOST_USER, DJANGO_EMAIL_HOST_PASSWORD, DJANGO_EMAIL_RECIPIENT
 - DJANGO_RECAPTCHA_PUBLIC_KEY, DJANGO_RECAPTCHA_PRIVATE_KEY
 - BLS_REGISTRATION_KEY
 - POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_SERVER, POSTGRES_PORT
 - POSTGRES_SSLMODE (`prod` only)
 - Optional: DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS (comma-separated)

Load one into your shell with `source get_secrets.sh --env=dev|prod`.

## Run locally (docker)

```
source get_secrets.sh --env=dev
docker compose up --build
docker compose run --rm web python manage.py migrate
docker compose run --rm web python scripts/cpi_index_by_year.py --write-db
docker compose run --rm web python scripts/median_income_by_age_constant_dollars.py
```

The site runs at http://localhost:8000.

## Run locally (no docker for Django)

```
source venvs/portfolio/bin/activate
pip install ".[etl]"
source get_secrets.sh --env=dev
docker compose up -d db
cd portfolio && python manage.py migrate && python manage.py runserver
```

## ETL (yearly)

BLS data changes once a year. To update it:

1. Download the CPI Excel file to `portfolio/data/r-cpi-u-rs-allitems.xlsx` (see `portfolio/scripts/cpi_index_by_year.py`).
2. Run `--process-data`, which writes `portfolio/data/cpi_index_by_year.csv`. Commit both files.
3. Run both scripts against each env:

```
source get_secrets.sh --env=prod   # or dev
cd portfolio
python scripts/cpi_index_by_year.py --write-db
python scripts/median_income_by_age_constant_dollars.py
```

## Deploy (Fly.io)

First time:

```
fly launch --no-deploy                     # pick an app name/region; keep the existing fly.toml
fly secrets import < portfolio/_prod.env
fly certs add loriendream.com && fly certs add www.loriendream.com
```

Every deploy:

```
fly deploy
```

`fly deploy` runs `python manage.py migrate` before releasing. Machines stop when idle and start on the next request.

## Backup / restore

```
source get_secrets.sh --env=prod
bash db/backup.sh                                # -> backups/portfolio_prod_<timestamp>.dump
bash db/restore.sh backups/<file>.dump           # restores into the current env
```

Both scripts run `pg_dump`/`pg_restore` through a `postgres:17` container, so you don't need Postgres installed locally. To test a risky schema change, create a temporary Neon branch, point `POSTGRES_SERVER` at it, and delete the branch afterward.
