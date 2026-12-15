"""
Process CPI-U-RS data from manually downloaded BLS Excel file.

BLS blocks automated requests, so file must be manually downloaded.
Script reads the Excel file, writes CSV, and optionally writes to Postgres. Commit both files in portfolio/data/.

Download from: https://www.bls.gov/cpi/research-series/r-cpi-u-rs-home.htm
File: "Updated R-CPI-U-RS, All items, 1977-2024 (XLSX)"
Save to: portfolio/data/r-cpi-u-rs-allitems.xlsx

Usage:
  --process-data: Process Excel, write CSV
  --write-db: Write to Postgres database
"""


from portfoliopython.etl_postgres import Postgres
import polars as pl
import os
import argparse
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / 'data'
XLSX_PATH = DATA_DIR / 'r-cpi-u-rs-allitems.xlsx'
CSV_PATH = DATA_DIR / 'cpi_index_by_year.csv'


def process_data() -> pl.DataFrame:
    """Read, process, and save CPI data to CSV."""

    df = pl.read_excel(XLSX_PATH)

    headers = df.row(4)
    df = df[5:]
    df.columns = headers

    df = df.select(['YEAR', 'AVG'])
    df = df.rename({'YEAR': 'year', 'AVG': 'cpi_index_avg'})

    # strict=False + filter drops footnote rows; round to match BLS's published 1-decimal avgs
    df = df.with_columns(
        pl.col('year').cast(pl.Int64, strict=False),
        pl.col('cpi_index_avg').cast(pl.Float64, strict=False).round(1)
    ).filter(pl.col('year').is_not_null())

    df = df.with_columns(
        pl.when(pl.col('year') == 1977)
        .then(100)
        .otherwise(pl.col('cpi_index_avg'))
        .alias('cpi_index_avg')
    )

    print(df)

    df.write_csv(CSV_PATH)

    return df


def write_to_db() -> None:
    """Read CSV and write to Postgres."""

    df = pl.read_csv(CSV_PATH)

    postgres = Postgres(
        username=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD'),
        server=os.getenv('POSTGRES_SERVER'),
        port=os.getenv('POSTGRES_PORT'),
        database=os.getenv('POSTGRES_DB'),
        sslmode=os.getenv('POSTGRES_SSLMODE')
    )
    postgres.write_df(df, 'cpi_index_by_year')


def main() -> None:
    parser = argparse.ArgumentParser(description='Process CPI data')
    parser.add_argument('--process-data', action='store_true', help='Create csv')
    parser.add_argument('--write-db', action='store_true', help='Read csv and write to database')
    args = parser.parse_args()

    if args.process_data:
        process_data()
    if args.write_db:
        write_to_db()


if __name__ == '__main__':
    main()