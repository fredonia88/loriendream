-- Annual payment on a 30-year fixed mortgage for the median new home (20% down),
-- as a share of median full-time earnings at 25 to 34. All nominal, so the ratio needs no deflating.
with fred as (
    select series_id, year, avg(value) as value
    from {{ ref('stg_fred__observations') }}
    group by 1, 2
),

earnings as (
    select year, weekly_earnings * 52 as annual_earnings
    from {{ ref('stg_bls__weekly_earnings') }}
    where age_group = '25 to 34'
),

inputs as (
    select
        e.year,
        p.value as median_home_price,
        r.value as mortgage_rate,
        p.value * 0.8 as loan,
        r.value / 1200 as monthly_rate,
        e.annual_earnings
    from earnings e
    join fred p on p.year = e.year and p.series_id = 'MSPUS'
    join fred r on r.year = e.year and r.series_id = 'MORTGAGE30US'
),

payments as (
    select *, 12 * loan * monthly_rate / (1 - power(1 + monthly_rate, -360)) as annual_payment
    from inputs
)

select
    year,
    round(median_home_price)::float as median_home_price,
    round(mortgage_rate, 2)::float as mortgage_rate,
    round(annual_payment)::float as annual_payment,
    round(annual_earnings)::float as annual_earnings,
    round(100 * annual_payment / annual_earnings, 1)::float as payment_share_pct
from payments
