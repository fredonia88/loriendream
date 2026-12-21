select
    year::int as year,
    cpi_index_avg::numeric as cpi_index_avg
from {{ source('raw', 'raw_cpi_index_by_year') }}
