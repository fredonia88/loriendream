import os
from datetime import date
import shutil
import subprocess
from pathlib import Path

import polars as pl
import pytest
from django.db import connection
from django.test import Client
from ld.etl_postgres import Postgres

pytestmark = pytest.mark.django_db(transaction=True)
DBT_DIR = Path(__file__).resolve().parents[2] / 'dbt'


def _test_db() -> Postgres:
    s = connection.settings_dict
    return Postgres(s['USER'], s['PASSWORD'], s['HOST'], s['PORT'], s['NAME'], s['OPTIONS'].get('sslmode'))


def test_write_read_roundtrip() -> None:
    pg = _test_db()
    df = pl.DataFrame({'year': [1977, 1978], 'cpi_index_avg': [100.0, 104.4]})
    pg.write_df(df, 'raw_cpi_index_by_year')
    assert pg.query_to_df('select * from raw_cpi_index_by_year order by year').equals(df)


@pytest.mark.skipif(not shutil.which('dbt'), reason='dbt not installed')
def test_raw_to_dbt_to_views(client: Client) -> None:
    """Raw ETL tables -> dbt build -> Django endpoints, end to end (no BLS API call)."""

    ages = ['16 to 24 years', '25 to 34 years', '65 years and over']
    years = [1984, 1994, 2004]
    pg = _test_db()
    pg.write_df(pl.DataFrame({
        'series_id': [f's{a}' for a in range(3) for _ in years],
        'demographic_age': [a for a in ages for _ in years],
        'year': years * 3,
        'weekly_earnings': [100.0, 200.0, 400.0] * 3,
    }), 'raw_bls_weekly_earnings')
    pg.write_df(pl.DataFrame({'year': years, 'cpi_index_avg': [100.0, 200.0, 400.0]}), 'raw_cpi_index_by_year')
    pg.write_df(pl.DataFrame({'series_id': ['CUUR0000SEEB03'] * 3, 'year': years, 'index_value': [50.0, 100.0, 300.0]}), 'raw_bls_cpi_series')
    pg.write_df(pl.DataFrame({
        'series_id': ['MSPUS'] * 3 + ['MORTGAGE30US'] * 3,
        'date': [date(y, 1, 1) for y in years] * 2,
        'value': [100000.0, 150000.0, 200000.0, 6.0, 6.0, 6.0],
    }), 'raw_fred_observations')

    s = connection.settings_dict
    env = {**os.environ, 'POSTGRES_SERVER': s['HOST'], 'POSTGRES_PORT': str(s['PORT']), 'POSTGRES_USER': s['USER'],
           'POSTGRES_PASSWORD': s['PASSWORD'], 'POSTGRES_DB': s['NAME'], 'POSTGRES_SSLMODE': s['OPTIONS'].get('sslmode') or 'prefer'}
    run = subprocess.run(['dbt', 'build', '--quiet'], cwd=DBT_DIR, env=env, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr

    # every year is worth 400/cpi * weekly * 52 = 400 * 52 in 2004 dollars
    chart = client.get('/bls/chart-data').json()
    assert [d['label'] for d in chart] == ['16 to 24', '25 to 34', '65+']
    assert {p['y'] for p in chart[0]['data']} == {400 * 52}

    # childcare isn't in the 1991 base year here, so the mart is empty; housing: born 1960s at 25-34 in 1994
    housing = client.get('/bls/housing-data').json()
    assert [h['birth_decade'] for h in housing] == [1960, 1970]
    loan, r = 150000 * 0.8, 0.06 / 12
    assert housing[0]['annual_payment'] == round(12 * loan * r / (1 - (1 + r) ** -360))
    assert housing[0]['payment_share_pct'] == round(100 * housing[0]['annual_payment'] / (200 * 52), 1)
    assert client.get('/bls/childcare-data').json() == []

    # born 1960s: 16-24 in 1984, 25-34 in 1994; born 1970s: 16-24 in 1994, 25-34 in 2004
    cohorts = client.get('/bls/cohort-data').json()
    assert cohorts['labels'] == ['16 to 24', '25 to 34']
    assert [d['label'] for d in cohorts['datasets']] == ['Born 1960s', 'Born 1970s']
    assert [p['year'] for p in cohorts['datasets'][0]['data']] == [1984, 1994]

    with connection.cursor() as c:
        c.execute('truncate median_earnings_by_age, median_earnings_by_birth_cohort, housing_affordability_by_birth_cohort, childcare_vs_earnings_by_year')
