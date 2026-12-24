-- Mortgage payment share when each birth decade was 25 to 34 (e.g. born 1960s -> 1994).
select
    c.birth_decade as id,
    c.birth_decade,
    h.*
from {{ ref('median_earnings_by_birth_cohort') }} c
join {{ ref('housing_affordability_by_year') }} h using (year)
where c.age_group = '25 to 34'
