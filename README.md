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
docker compose exec web python scripts/bls_weekly_earnings.py
docker compose exec web python scripts/bls_cpi_series.py
docker compose exec web python scripts/fred_series.py        # needs FRED_API_KEY
(cd dbt && set -a && source ../.env && set +a && dbt build)   # needs the [dbt] extra in your venv
```

The site runs at http://localhost:8000.

## Run locally (no docker for Django)

```
python3.14 -m venv venvs/ld
source venvs/ld/bin/activate
pip install -e ".[etl]"
docker compose up -d db
cd loriendream && python manage.py migrate && python manage.py runserver
```

## Tests

```
pip install -e ".[etl,test]"
docker compose up -d db   # integration tests use a test_ copy of the dev db
pytest                    # or: pytest tests/unit
```

CI (`.github/workflows/ci.yml`) runs them on every PR and before each deploy.

## ETL (yearly)

BLS data changes once a year. To update it:

1. Download the CPI Excel file to `loriendream/data/r-cpi-u-rs-allitems.xlsx` (see `loriendream/scripts/cpi_index_by_year.py`).
2. Run `--process-data`, which writes `loriendream/data/cpi_index_by_year.csv`. Commit both files.
3. Load raw data into prod, then transform it with dbt:

```
(set -a; source .env.prod; set +a
 cd loriendream && python scripts/cpi_index_by_year.py --write-db && python scripts/bls_weekly_earnings.py \
   && python scripts/bls_cpi_series.py && python scripts/fred_series.py
 cd ../dbt && dbt build)
```

### Pipeline

Python loads raw tables (`raw_cpi_index_by_year`, `raw_bls_weekly_earnings`, `raw_bls_cpi_series`, `raw_fred_observations`; nominal). FRED needs `FRED_API_KEY` in `.env` / `.env.prod`. dbt (`dbt/`, dbt Core v1, `pip install -e ".[dbt]"`) builds `staging.*` views and the `public` marts Django reads:

| Mart | Served by |
|---|---|
| `median_earnings_by_age` | `/bls/chart-data` |
| `median_earnings_by_birth_cohort` | `/bls/cohort-data` |
| `housing_affordability_by_birth_cohort` | `/bls/housing-data` |
| `childcare_vs_earnings_by_year` | `/bls/childcare-data` |

`dbt/profiles.yml` reads the same `POSTGRES_*` vars as Django. CI runs a raw → dbt → view test.

Manual data (git- and docker-ignored, not redistributable):

- **Freddie Mac Single-Family Loan-Level Dataset, sample files** (first-time buyer home prices, 1999+). Sign in to Clarity from [the dataset page](https://freddiemac.com/research/datasets/sf-loanlevel-dataset), download the sample zips, unzip into `loriendream/data/freddie_sample/`. Only `sample_orig_*.txt` is used. Column layout: `general_user_guide_*.pdf` in the same folder (layout changed in Release 47, July 2026).

Deploy order: the BLS page reads dbt marts, so load raw data and run `dbt build` against prod before merging BLS changes.

## Deploy (Fly.io)

First time:

```
fly apps create loriendream --org personal
fly secrets import < .env.prod
fly certs add loriendream.com && fly certs add www.loriendream.com
```

Every deploy: push to `main` (GitHub Action `.github/workflows/ci.yml`: tests, then deploy; secret `FLY_API_TOKEN`), or manually:

```
fly deploy
```

`*.fly.dev` redirects to `loriendream.com` (`DJANGO_CANONICAL_HOST` in `fly.toml`).

`fly deploy` runs `python manage.py migrate` before releasing. Machines stop when idle and start on the next request.

Region `iad` (Ashburn, VA; near Neon `aws-us-east-2`).

## DNS

Managed with OpenTofu in `infra/cloudflare/`. Token (Zone:DNS:Edit + Zone:Zone:Read) in `infra/.env` (gitignored); state is local and gitignored.

```
cd infra/cloudflare
(set -a; source ../.env; set +a; tofu plan)   # then tofu apply
```

Registrar: AWS (Route 53 Domains). DNS: Cloudflare, records **DNS only** (grey cloud) so Fly terminates TLS:

| Type | Name | Content |
|---|---|---|
| A | `@` | `66.241.124.22` |
| AAAA | `@` | `2a09:8280:1::257:f18:0` |
| CNAME | `www` | `loriendream.fly.dev` |

## Backup / restore

```
bash db/backup.sh                                              # dev (reads .env)
(set -a; source .env.prod; set +a; bash db/backup.sh)          # prod
bash db/restore.sh backups/<file>.dump                         # restores into dev
```

Both scripts run `pg_dump`/`pg_restore` through a `postgres:18` container, so you don't need Postgres installed locally. To test a risky schema change, create a temporary Neon branch, point `POSTGRES_SERVER` at it, and delete the branch afterward.
