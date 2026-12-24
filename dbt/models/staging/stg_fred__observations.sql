select
    series_id,
    date::date as date,
    extract(year from date::date)::int as year,
    value::numeric as value
from {{ source('raw', 'raw_fred_observations') }}
