-- LN2: Eine strengere Schwelle darf nie mehr gültige Monate liefern als eine
-- lockerere. Verletzung hiesse, dass die Schwellenlogik falsch ist.
select s.site_code, s.year, s.coverage_threshold, s.n_valid_months,
       l.coverage_threshold as looser_threshold, l.n_valid_months as looser_valid
from {{ ref('mart_annual_temp_sensitivity') }} s
join {{ ref('mart_annual_temp_sensitivity') }} l
  on s.site_code = l.site_code and s.year = l.year
 and l.coverage_threshold < s.coverage_threshold
where s.n_valid_months > l.n_valid_months
