"""
Raw BLS median usual weekly earnings (full-time wage & salary workers) by age -> raw_bls_weekly_earnings.
Nominal dollars, annual averages. Transforms live in dbt (dbt/models).

Series IDs
https://www.bls.gov/webapps/legacy/cpswktab3.htm
LEU0252881500 -- 16 years and over
LEU0252886300 -- 16 to 24 years
LEU0252888500 -- 25 to 34 years
LEU0252889100 -- 35 to 44 years
LEU0252889700 -- 45 to 54 years
LEU0252890900 -- 55 to 64 years
LEU0252891500 -- 65 years and over
"""

from ld.etl_postgres import Postgres
import requests
import json
import polars as pl
import os

URL = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'
SERIES = ['LEU0252881500', 'LEU0252886300', 'LEU0252888500', 'LEU0252889100', 'LEU0252889700', 'LEU0252890900', 'LEU0252891500']
START = 1979
END = 2025
TABLE = 'raw_bls_weekly_earnings'


def year_windows(start: int, end: int) -> list[tuple[int, int]]:
    """BLS API allows 20 years per request."""

    return [(i, min(i + 19, end)) for i in range(start, end, 20)]


def parse_series(series: list[dict]) -> list[pl.DataFrame]:
    """One df per series: annual avg (Q05) rows with series_id and age."""

    dfs = []
    for s in series:
        rows = [d for d in s['data'] if d['period'] == 'Q05']
        dfs.append(pl.DataFrame({
            'series_id': [s['seriesID']] * len(rows),
            'demographic_age': [s['catalog']['demographic_age']] * len(rows),
            'year': [int(d['year']) for d in rows],
            'weekly_earnings': [float(d['value']) for d in rows],
        }, schema={'series_id': pl.String, 'demographic_age': pl.String, 'year': pl.Int64, 'weekly_earnings': pl.Float64}))
    return dfs


def fetch_bls(start: int, end: int) -> pl.DataFrame:
    """Pull all series from the BLS API."""

    dfs = []
    for startyear, endyear in year_windows(start, end):
        print(startyear, endyear)
        data = json.dumps({
            'seriesid': SERIES,
            'startyear': str(startyear),
            'endyear': str(endyear),
            'catalog': True,
            'calculations': False,
            'annualaverage': True,
            'aspects': False,
            'registrationkey': os.getenv('BLS_REGISTRATION_KEY')
        })
        response = requests.post(URL, data=data, headers={'Content-type': 'application/json'})
        if response.next:
            raise Exception('Response contains next! Be sure to accomodate this!')
        dfs += parse_series(json.loads(response.text)['Results']['series'])

    return pl.concat(dfs).sort(['series_id', 'year'])


def main() -> None:
    Postgres.from_env().write_df(fetch_bls(START, END), TABLE)


if __name__ == '__main__':
    main()
