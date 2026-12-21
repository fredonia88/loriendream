-- Yearly median earnings (weekly x 52) by age group, in constant dollars of the latest year.
with earnings as (
    select * from {{ ref('stg_bls__weekly_earnings') }}
),

cpi as (
    select * from {{ ref('stg_cpi__index_by_year') }}
),

base as (
    select cpi.year as base_year, cpi.cpi_index_avg as base_index
    from cpi
    where cpi.year = (select max(year) from earnings)
)

select
    row_number() over (order by e.age_min, e.year) as id,
    e.year,
    e.age_group,
    e.age_min,
    e.age_max,
    round(e.weekly_earnings * 52 * base.base_index / cpi.cpi_index_avg, 2)::float as yearly_earnings_constant_dollars,
    base.base_year as constant_dollars_year
from earnings e
join cpi using (year)
cross join base
