import polars as pl
import pytest
from polars.testing import assert_frame_equal
from ld.etl_postgres import Postgres
from scripts import cpi_index_by_year as cpi
from scripts import median_income_by_age_constant_dollars as median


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
    assert median.year_windows(1979, 2025) == [(1979, 1998), (1999, 2018), (2019, 2025)]


def test_parse_series() -> None:
    series = [{'catalog': {'demographic_age': '16 to 24 years'},
               'data': [{'year': '2024', 'period': 'Q05', 'value': '700', 'footnotes': [{}]},
                        {'year': '2024', 'period': 'Q01', 'value': '690', 'footnotes': [{}]}]}]
    df = median.parse_series(series)[0]
    assert df.to_dicts() == [{'demographic_age': '16 to 24 years', 'year': '2024', 'period': 'Q05', 'value': '700'}]


def test_to_constant_dollars() -> None:
    weekly = pl.DataFrame({'year': [2000, 2025], 'demographic_age': ['a', 'a'], 'value': [100.0, 200.0]})
    cpi_df = pl.DataFrame({'year': [2000, 2025], 'cpi_index_avg': [200.0, 400.0]})
    df = median.to_constant_dollars(weekly, cpi_df, 2025)
    assert df['yearly_value_constant_dollars'].to_list() == [100 * 2 * 52, 200 * 52]


def test_percent_change() -> None:
    df = pl.DataFrame({'year': [1979, 2025, 1979, 2025], 'demographic_age': ['a', 'a', 'b', 'b'],
                       'yearly_value_constant_dollars': [100.0, 150.0, 100.0, 90.0]})
    out = median.percent_change(df, 1979, 2025).sort('demographic_age')
    assert out['percent_change_in_income'].to_list() == [50.0, -10.0]
