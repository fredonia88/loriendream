-- Growth since 1991 (= 100): day care and preschool prices vs all prices (R-CPI-U-RS) vs earnings at 25 to 34.
{% set base_year = 1991 %}
with childcare as (
    select year, index_value from {{ ref('stg_bls__cpi_series') }} where series_id = 'CUUR0000SEEB03'
),

all_items as (
    select year, cpi_index_avg as index_value from {{ ref('stg_cpi__index_by_year') }}
),

earnings as (
    select year, weekly_earnings as index_value from {{ ref('stg_bls__weekly_earnings') }} where age_group = '25 to 34'
),

joined as (
    select year, c.index_value as childcare, a.index_value as all_items, e.index_value as earnings
    from childcare c
    join all_items a using (year)
    join earnings e using (year)
)

select
    j.year as id,
    j.year,
    round(100 * j.childcare / b.childcare, 1)::float as childcare_index,
    round(100 * j.all_items / b.all_items, 1)::float as all_items_index,
    round(100 * j.earnings / b.earnings, 1)::float as earnings_25_34_index
from joined j
cross join (select * from joined where year = {{ base_year }}) b
