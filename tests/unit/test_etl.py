import polars as pl
import pytest
from polars.testing import assert_frame_equal
from ld.etl_postgres import Postgres
from scripts import cpi_index_by_year as cpi
from scripts import bls_weekly_earnings as bls
from scripts import bls_cpi_series, fred_series


def test_postgres_uri() -> None:
    assert Postgres('u', 'p', 'h', 5432, 'db').uri == 'postgresql://u:p@h:5432/db'
    assert Postgres('u', 'p', 'h', 5432, 'db', 'require').uri.endswith('/db?sslmode=require')


def test_postgres_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k, v in {'POSTGRES_USER': 'u', 'POSTGRES_PASSWORD': 'p', 'POSTGRES_SERVER': 'h',
                 'POSTGRES_PORT': '5432', 'POSTGRES_DB': 'db', 'POSTGRES_SSLMODE': 'require'}.items():
        monkeypatch.setenv(k, v)
    assert Postgres.from_env().uri == 'postgresql://u:p@h:5432/db?sslmode=require'


def test_cpi_transform_matches_committed_csv() -> None:
    df = cpi.transform(pl.read_excel(cpi.XLSX_PATH))
    assert_frame_equal(df, pl.read_csv(cpi.CSV_PATH), check_dtypes=False)


def test_cpi_transform_drops_footnotes_and_rebases_1977() -> None:
    raw = pl.DataFrame({'a': ['t', '', '', '', 'YEAR', '1977', '1978', 'Note: missing Oct'],
                        'b': [None, None, None, None, 'AVG', None, '104.44', None]})
    df = cpi.transform(raw)
    assert df.to_dicts() == [{'year': 1977, 'cpi_index_avg': 100.0}, {'year': 1978, 'cpi_index_avg': 104.4}]


def test_year_windows() -> None:
    assert bls.year_windows(1979, 2025) == [(1979, 1998), (1999, 2018), (2019, 2025)]


def test_parse_series() -> None:
    series = [{'seriesID': 'LEU0252886300', 'catalog': {'demographic_age': '16 to 24 years'},
               'data': [{'year': '2024', 'period': 'Q05', 'value': '700', 'footnotes': [{}]},
                        {'year': '2024', 'period': 'Q01', 'value': '690', 'footnotes': [{}]}]}]
    df = bls.parse_series(series)[0]
    assert df.to_dicts() == [{'series_id': 'LEU0252886300', 'demographic_age': '16 to 24 years', 'year': 2024, 'weekly_earnings': 700.0}]


def test_parse_cpi_series_keeps_annual_average() -> None:
    series = [{'seriesID': 'CUUR0000SEEB03', 'data': [{'year': '2024', 'period': 'M13', 'value': '380.1'},
                                                       {'year': '2024', 'period': 'M12', 'value': '385.0'}]}]
    assert bls_cpi_series.parse_series(series).to_dicts() == [{'series_id': 'CUUR0000SEEB03', 'year': 2024, 'index_value': 380.1}]


def test_parse_fred_drops_missing() -> None:
    df = fred_series.parse_observations('MSPUS', [{'date': '2024-01-01', 'value': '420000'}, {'date': '2024-04-01', 'value': '.'}])
    assert df.height == 1 and df['date'][0].isoformat() == '2024-01-01' and df['value'][0] == 420000.0
