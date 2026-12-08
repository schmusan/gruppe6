-- LN2: Reproduzierbarkeit von LN1. Bei der Referenzschwelle (0.8) muss das
-- Sensitivitätsmodell für jedes Jahr dieselbe Vollständigkeit und dasselbe
-- Jahresmittel liefern wie mart_annual_temp.
select a.site_code, a.year, a.is_complete, s.is_complete as s_complete,
       a.t2m_annual_c, s.t2m_annual_c as s_t2m
from {{ ref('mart_annual_temp') }} a
full outer join (
    select * from {{ ref('mart_annual_temp_sensitivity') }}
    where coverage_threshold = {{ var('min_month_coverage') }}
) s using (site_code, year)
where coalesce(a.is_complete, false) <> coalesce(s.is_complete, false)
   or (a.t2m_annual_c is null) <> (s.t2m_annual_c is null)
   or abs(a.t2m_annual_c - s.t2m_annual_c) > 0.0011
