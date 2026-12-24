select
    series_id,
    year::int as year,
    index_value::numeric as index_value
from {{ source('raw', 'raw_bls_cpi_series') }}
