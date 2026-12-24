"""
Raw FRED observations -> raw_fred_observations. Needs FRED_API_KEY.

MSPUS        -- Median sales price of houses sold (new homes, Census/HUD), quarterly, $
MORTGAGE30US -- 30-year fixed mortgage average (Freddie Mac PMMS), weekly, %
"""

import os

import polars as pl
import requests
from ld.etl_postgres import Postgres

URL = 'https://api.stlouisfed.org/fred/series/observations'
SERIES = ['MSPUS', 'MORTGAGE30US']
START = '1979-01-01'
TABLE = 'raw_fred_observations'


def parse_observations(series_id: str, observations: list[dict]) -> pl.DataFrame:
    """Drop FRED's '.' placeholders for missing values."""

    rows = [(series_id, o['date'], float(o['value'])) for o in observations if o['value'] != '.']
    return pl.DataFrame(rows, schema={'series_id': pl.String, 'date': pl.String, 'value': pl.Float64}, orient='row') \
        .with_columns(pl.col('date').str.to_date())


def fetch_fred(series_id: str) -> pl.DataFrame:
    params = {'series_id': series_id, 'api_key': os.environ['FRED_API_KEY'], 'file_type': 'json', 'observation_start': START}
    resp = requests.get(URL, params=params, timeout=60)
    resp.raise_for_status()
    return parse_observations(series_id, resp.json()['observations'])


def main() -> None:
    Postgres.from_env().write_df(pl.concat(fetch_fred(s) for s in SERIES), TABLE)


if __name__ == '__main__':
    main()
