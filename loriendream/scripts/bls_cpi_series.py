"""
Raw BLS CPI-U price indexes (annual averages, period M13) -> raw_bls_cpi_series.

CUUR0000SEEB03 -- Day care and preschool (Dec 1990 = 100)
"""

import polars as pl
from ld.etl_postgres import Postgres
from ld.bls import post_bls

SERIES = ['CUUR0000SEEB03']
START = 1990
END = 2025
TABLE = 'raw_bls_cpi_series'


def parse_series(series: list[dict]) -> pl.DataFrame:
    """Annual average rows: series_id, year, index_value."""

    rows = [(s['seriesID'], int(d['year']), float(d['value'])) for s in series for d in s['data'] if d['period'] == 'M13']
    return pl.DataFrame(rows, schema={'series_id': pl.String, 'year': pl.Int64, 'index_value': pl.Float64}, orient='row')


def main() -> None:
    df = parse_series(post_bls(SERIES, START, END)).sort(['series_id', 'year'])
    Postgres.from_env().write_df(df, TABLE)


if __name__ == '__main__':
    main()
