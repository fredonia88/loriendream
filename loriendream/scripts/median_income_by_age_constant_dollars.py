"""
Median weekly earnings by age (BLS API) -> yearly income in constant END-year dollars.

Series IDs
https://www.bls.gov/webapps/legacy/cpswktab3.htm
LEU0252881500 -- 16 years and over, use
LEU0252886300 -- 16 to 24 years, use
LEU0252886500 -- 16 to 19 years
LEU0252887100 -- 20 to 24 years
LEU0252887700 -- 25 years and over
LEU0252887900 -- 25 to 54 years
LEU0252888500 -- 25 to 34 years, use
LEU0252889100 -- 35 to 44 years, use
LEU0252889700 -- 45 to 54 years, use
LEU0252890300 -- 55 years and over
LEU0252890900 -- 55 to 64 years, use
LEU0252891500 -- 65 years and over, use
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


def year_windows(start: int, end: int) -> list[tuple[int, int]]:
    """BLS API allows 20 years per request."""

    return [(i, min(i + 19, end)) for i in range(start, end, 20)]


def parse_series(series: list[dict]) -> list[pl.DataFrame]:
    """One df per series: annual avg (Q05) rows joined with catalog columns."""

    dfs = []
    for s in series:
        data_df = pl.DataFrame(s['data']).filter(pl.col('period') == 'Q05')
        catalog_df = pl.DataFrame(s['catalog']).select(pl.all().repeat_by(len(data_df)).flatten())
        df = pl.concat([catalog_df, data_df], how='horizontal')
        dfs.append(df.drop('footnotes'))  # column is inconsistent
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

    df = pl.DataFrame(pl.concat(dfs, how='vertical'), schema_overrides={'year': pl.Int64, 'value': pl.Float64})
    return df.filter(pl.col('demographic_age') != '16 years and over')


def to_constant_dollars(df: pl.DataFrame, cpi_df: pl.DataFrame, base_year: int) -> pl.DataFrame:
    """Weekly nominal -> yearly constant base_year dollars."""

    df = df.join(cpi_df, 'year', 'left')
    base_index = df.filter(pl.col('year') == base_year).select('cpi_index_avg').min().item()
    df = df.with_columns((pl.lit(base_index) / pl.col('cpi_index_avg') * pl.col('value') * 52).alias('yearly_value_constant_dollars'))
    return df.select(['year', 'demographic_age', 'yearly_value_constant_dollars']).sort(['demographic_age', 'year'])


def percent_change(df: pl.DataFrame, start: int, end: int) -> pl.DataFrame:
    """Percent change in income per age group, start -> end."""

    col = 'yearly_value_constant_dollars'
    starting = df.filter(pl.col('year') == start).select(['demographic_age', pl.col(col).alias('starting_value_constant_dollars')])
    ending = df.filter(pl.col('year') == end).select(['demographic_age', pl.col(col).alias('ending_value_constant_dollars')])
    df = starting.join(ending, 'demographic_age', 'inner')
    return df.with_columns(
        ((pl.col('ending_value_constant_dollars') / pl.col('starting_value_constant_dollars') - 1) * 100).round(1).alias('percent_change_in_income')
    )


def main() -> None:
    postgres = Postgres.from_env()
    cpi_df = postgres.query_to_df('select year, cpi_index_avg from cpi_index_by_year')
    final_df = to_constant_dollars(fetch_bls(START, END), cpi_df, END)
    postgres.write_df(final_df, 'median_income_by_age_constant_dollars', add_id_column=True)
    postgres.write_df(percent_change(final_df, START, END), 'median_income_percent_change_by_age_constant_dollars', add_id_column=True)


if __name__ == '__main__':
    main()
