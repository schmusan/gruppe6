-- Mart (LN2, Serving): lückenlose Monatsreihe pro Station mit Datenabdeckung.
--
-- Grain: eine Zeile = eine Station × ein Kalendermonat, OHNE Lücken zwischen
-- dem ersten und dem letzten Monat mit Daten der Station.
--
-- Warum ein eigenes Modell? mart_monthly_temp enthält nur Monate, in denen
-- mindestens eine Stundenzeile existiert. Ein Monat ganz ohne Zeilen fehlt dort
-- einfach und wäre im Dashboard unsichtbar. Hier erzeugt ein Kalender (Spine)
-- jeden Monat; fehlende Monate erhalten coverage = 0 und ein LEERES
-- Monatsmittel (NULL, nicht 0 °C), damit eine Lücke nie als Messwert zählt.
--
-- Nenner der Abdeckung: erwartete Stunden = Tage des Monats × 24. last_day()
-- berücksichtigt Monatslängen und Schaltjahre (Februar 2024 = 696 Stunden).
-- Zähler: Stunden mit gültiger 2-m-Temperatur nach der Bereinigung in
-- stg_noaa_hourly (Fehlcodes und Duplikate sind dort bereits entfernt, eine
-- Stunde kann also höchstens einmal zählen; Test assert_coverage_in_range).
-- Fehlende Zeitstempel (Stunde fehlt ganz in der Datei) und Stunden mit
-- Fehlcode zählen beide als "ohne gültigen Wert".

with bounds as (

    select site_code, min(month_start) as first_month, max(month_start) as last_month
    from {{ ref('mart_monthly_temp') }}
    group by site_code

),

spine as (

    select
        b.site_code,
        cast(m.month_start as date) as month_start
    from bounds b,
        generate_series(b.first_month, b.last_month, interval 1 month) as m(month_start)

),

joined as (

    select
        s.site_code,
        s.month_start,
        year(s.month_start)                                    as year,
        month(s.month_start)                                   as month,
        day(last_day(s.month_start)) * 24                      as n_expected_hours,
        coalesce(t.n_rows, 0)                                  as n_rows,
        coalesce(t.n_valid_hours, 0)                           as n_valid_hours,
        t.t2m_mean_c,
        t.month_start is not null                              as has_rows
    from spine s
    left join {{ ref('mart_monthly_temp') }} t using (site_code, month_start)

)

select
    j.site_code,
    st.station_name,
    st.region,
    st.hemisphere,
    j.year,
    j.month,
    j.month_start,
    j.n_expected_hours,
    j.n_rows,
    j.n_valid_hours,
    j.n_expected_hours - j.n_valid_hours                       as n_missing_hours,
    round(j.n_valid_hours / j.n_expected_hours, 4)             as coverage,
    j.has_rows,
    -- gleiche Regel wie in mart_monthly_temp (Referenzschwelle aus LN1)
    j.n_valid_hours >= {{ var('min_month_coverage') }} * j.n_expected_hours as is_valid,
    case
        when not j.has_rows or j.n_valid_hours = 0 then 'keine gültigen Daten'
        when j.n_valid_hours >= {{ var('min_month_coverage') }} * j.n_expected_hours then 'gültig'
        else 'unter Schwelle'
    end                                                        as coverage_status,
    -- Monat, in den der Download fällt: bei der Abfrage noch nicht abgeschlossen
    j.month_start = date_trunc('month', date '{{ var("download_date") }}') as is_incomplete_at_download,
    case when j.n_valid_hours > 0 then j.t2m_mean_c end        as t2m_mean_c
from joined j
left join {{ ref('stations') }} st using (site_code)
