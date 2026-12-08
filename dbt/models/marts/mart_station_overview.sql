-- Mart (LN2, Serving): eine Zeile pro Station mit allem, was Nutzende für
-- einen fairen Vergleich der Trends brauchen (Feedback Kolloquium 1, Frage 1):
-- Lage, Höhe, Messdauer, Datenlücken und Zahl der vollständigen Jahre.
--
-- Grain: eine Zeile = eine Station. Alle Kennzahlen gelten für die
-- Referenzschwelle var('min_month_coverage').
-- Koordinaten und Höhe stammen aus dem Seed stations: Werte des NOAA-GML-
-- Stationsverzeichnisses (Quelle in metadata_source, geprüft am
-- metadata_verified_on). Es sind Stationswerte, keine historisch geprüften
-- Koordinaten einzelner Messinstrumente.

with months as (

    select
        site_code,
        min(month_start)                                        as first_month,
        max(month_start)                                        as last_month,
        -- Dateizeitraum (first/last_month) und Zeitraum mit gültigen
        -- Temperaturen unterscheiden sich: BRW-Dateien ab 1973, gültige
        -- 2-m-Temperatur erst ab 1976; SPO-Datei 1975 ohne gültige Temperatur.
        min(month_start) filter (where n_valid_hours > 0)       as first_valid_month,
        max(month_start) filter (where n_valid_hours > 0)       as last_valid_month,
        count(*)                                                as n_months_in_period,
        count(*) filter (where is_valid)                        as n_valid_months,
        count(*) filter (where coverage_status = 'unter Schwelle')       as n_months_below_threshold,
        count(*) filter (where coverage_status = 'keine gültigen Daten') as n_months_without_data,
        sum(n_expected_hours)                                   as n_expected_hours,
        sum(n_valid_hours)                                      as n_valid_hours
    from {{ ref('mart_monthly_coverage') }}
    group by site_code

),

years as (

    select
        site_code,
        count(*) filter (where is_complete)                     as n_complete_years,
        min(year) filter (where is_complete)                    as first_complete_year,
        max(year) filter (where is_complete)                    as last_complete_year,
        round(avg(t2m_annual_c) filter (where is_complete), 2)  as t2m_mean_complete_years_c
    from {{ ref('mart_annual_temp') }}
    group by site_code

)

select
    s.site_code,
    s.station_name,
    s.region,
    s.hemisphere,
    s.setting,
    s.latitude_deg,
    s.longitude_deg,
    s.elevation_m,
    s.metadata_verified,
    s.metadata_verified_on,
    s.metadata_source,
    m.first_month,
    m.last_month,
    m.first_valid_month,
    m.last_valid_month,
    m.n_months_in_period,
    m.n_valid_months,
    m.n_months_below_threshold,
    m.n_months_without_data,
    round(m.n_valid_hours / m.n_expected_hours, 4)              as share_valid_hours,
    y.n_complete_years,
    y.first_complete_year,
    y.last_complete_year,
    y.last_complete_year - y.first_complete_year + 1            as n_years_span,
    y.t2m_mean_complete_years_c
from {{ ref('stations') }} s
left join months m using (site_code)
left join years y using (site_code)
