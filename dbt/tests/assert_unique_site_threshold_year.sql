-- LN2 Grain-Test: eine Zeile pro Station, Schwelle und Jahr.
select site_code, coverage_threshold, year, count(*) as n
from {{ ref('mart_annual_temp_sensitivity') }}
group by all
having count(*) > 1
