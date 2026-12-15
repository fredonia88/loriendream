from __future__ import annotations
import os
import polars as pl
from dotenv import load_dotenv
from sqlalchemy import create_engine

# repo-root .env (dev); never overrides vars already set (sourced .env.prod)
load_dotenv()

class Postgres:
    """Class to read and write from postgres db."""

    def __init__(
        self,
        username: str,
        password: str,
        server: str,
        port: int,
        database: str,
        sslmode: str | None = None
    ) -> None:
        self.uri = f'postgresql://{username}:{password}@{server}:{port}/{database}'
        if sslmode:
            self.uri += f'?sslmode={sslmode}'

    @classmethod
    def from_env(cls) -> Postgres:
        """Build from POSTGRES_* env vars."""

        return cls(
            username=os.getenv('POSTGRES_USER'),
            password=os.getenv('POSTGRES_PASSWORD'),
            server=os.getenv('POSTGRES_SERVER'),
            port=os.getenv('POSTGRES_PORT'),
            database=os.getenv('POSTGRES_DB'),
            sslmode=os.getenv('POSTGRES_SSLMODE')
        )

    def query_to_df(self, query: str) -> pl.DataFrame:
        """Run a query against postgres db into a polars df.
        
        :param query: The query to run.
        :type query: str
        :returns: A polars dataframe.
        :rtype: pl.DataFrame
        """
        return pl.read_database_uri(query=query, uri=self.uri)

    def write_df(self, df: pl.DataFrame, table_name: str, add_id_column: bool=False) -> None:
        """Write a polars df to postgres db.
        
        :param df: The dataframe to write.
        :type df: pl.DataFrame
        :param table_name: The table name to write to.
        :type table_name: str
        :param add_id_column: Add an id column to the front of the df.
        :type add_id_column: bool
        :returns: None.
        :rtype: None
        """
        
        if add_id_column:
            id_column = pl.Series('id', range(1, len(df) + 1))
            df.insert_column(0, id_column)
            
        engine = create_engine(self.uri)
        try:
            df.write_database(table_name=table_name, connection=engine, if_table_exists='replace')
        finally:
            engine.dispose()  # close pooled connections
        