-- LN2: Ein Monat ohne gültige Stunden darf kein Monatsmittel haben (sonst würde
-- eine Lücke z. B. als 0 °C gelesen), und ein Monat mit Mittelwert muss
-- gültige Stunden haben. Ausserdem: erwartete Stunden = Tage × 24 (672–744).
select *
from {{ ref('mart_monthly_coverage') }}
where (n_valid_hours = 0 and t2m_mean_c is not null)
   or (n_valid_hours > 0 and t2m_mean_c is null)
   or n_expected_hours not in (672, 696, 720, 744)
   or n_valid_hours > n_expected_hours
