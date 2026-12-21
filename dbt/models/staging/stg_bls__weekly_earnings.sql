-- One row per age group and year; drops the 16+ total. age_max is null for the open-ended 65+.
select
    year::int as year,
    series_id,
    regexp_replace(demographic_age, ' years( and over)?$', '')
        || case when demographic_age like '%and over' then '+' else '' end as age_group,
    substring(demographic_age from '^(\d+)')::int as age_min,
    substring(demographic_age from 'to (\d+)')::int as age_max,
    weekly_earnings::numeric as weekly_earnings
from {{ source('raw', 'raw_bls_weekly_earnings') }}
where demographic_age <> '16 years and over'
