-- Synthetic birth-decade cohorts: the age group whose birth years line up with the decade
-- (e.g. 25 to 34 in 1994 = born 1960-69). 65+ is open-ended, so it's dropped.
-- Keeps cohorts seen in at least two age groups.
with by_age as (
    select * from {{ ref('median_earnings_by_age') }}
    where age_max is not null
),

cohorts as (
    select year - age_max as birth_decade, *
    from by_age
    where (year - age_max) % 10 = 0
)

select
    row_number() over (order by birth_decade, age_min) as id,
    birth_decade,
    age_group,
    age_min,
    year,
    yearly_earnings_constant_dollars,
    constant_dollars_year
from cohorts
where birth_decade in (
    select birth_decade from cohorts group by birth_decade having count(*) >= 2
)
