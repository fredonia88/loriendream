import polars as pl
import pytest
from django.db import connection
from django.test import Client
from ld.etl_postgres import Postgres
from scripts import median_income_by_age_constant_dollars as median

pytestmark = pytest.mark.django_db(transaction=True)


def _test_db() -> Postgres:
    s = connection.settings_dict
    return Postgres(s['USER'], s['PASSWORD'], s['HOST'], s['PORT'], s['NAME'], s['OPTIONS'].get('sslmode'))


def test_write_read_roundtrip() -> None:
    pg = _test_db()
    df = pl.DataFrame({'year': [1977, 1978], 'cpi_index_avg': [100.0, 104.4]})
    pg.write_df(df, 'cpi_index_by_year')
    assert pg.query_to_df('select * from cpi_index_by_year order by year').equals(df)


def test_etl_output_served_by_bls_view(client: Client) -> None:
    """Transforms -> write_df -> Django view, end to end (no BLS API call)."""

    weekly = pl.DataFrame({'year': [1979, 2025], 'demographic_age': ['16 to 24 years'] * 2, 'value': [500.0, 700.0]})
    cpi_df = pl.DataFrame({'year': [1979, 2025], 'cpi_index_avg': [200.0, 400.0]})
    final = median.to_constant_dollars(weekly, cpi_df, 2025)

    pg = _test_db()
    pg.write_df(final, 'median_income_by_age_constant_dollars', add_id_column=True)
    pg.write_df(median.percent_change(final, 1979, 2025), 'median_income_percent_change_by_age_constant_dollars', add_id_column=True)

    chart = client.get('/bls/chart-data').json()
    assert [p['y'] for p in chart[0]['data']] == [500 * 2 * 52, 700 * 52]
    assert client.get('/bls/median-income-percent-change').json()[0]['percent_change_in_income'] == -30.0
