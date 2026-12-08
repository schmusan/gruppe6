-- Staging: bereinigte Stundenwerte der NOAA-Observatorien.
--
-- Grain: eine Zeile = eine Station × eine Stunde (UTC). Der Test
-- `unique_site_hour` in _staging.yml sichert diesen Grain ab.
--
-- Bereinigung:
--   1. Fehlcodes -> NULL. Jedes Feld hat laut NOAA-README (Abschnitt 5.3)
--      einen eigenen Code. Abweichung zur Doku: Für die Windgeschwindigkeit
--      nennt das README -999.9 (Feld 7). In den Rohdaten kommen -99.9 (BRW 9'611,
--      SPO 13'984, SUM 2'968 Stunden) und -999.9 (BRW 920, SUM 3'109) vor,
--      sonst keine negativen Werte. Die Prüfung "< 0" erfasst beide Codes.
--   2. Plausibilität: physikalisch unmögliche Werte -> NULL (Grenzen unten).
--   3. Duplikate: Falls eine Stunde mehrfach vorkommt, bleibt die erste Zeile.

with source as (

    select * from {{ source('noaa', 'hourly') }}

),

typed as (

    select
        upper(site_code)                                        as site_code,
        make_timestamp(year, month, day, hour, 0, 0)            as observed_at_utc,
        year, month, day, hour,

        nullif(wind_dir_deg, -999)                              as wind_dir_deg,
        case when wind_speed_ms < 0 then null else wind_speed_ms end as wind_speed_ms,
        nullif(wind_steadiness, -9)                             as wind_steadiness,
        case when pressure_hpa <= -999 then null else pressure_hpa end as pressure_hpa,
        case when temp_2m_c  <= -999 then null else temp_2m_c  end as temp_2m_c,
        case when temp_10m_c <= -999 then null else temp_10m_c end as temp_10m_c,
        case when temp_top_c <= -999 then null else temp_top_c end as temp_top_c,
        nullif(rel_humidity_pct, -99)                           as rel_humidity_pct,
        nullif(precip_mm_h, -99)                                as precip_mm_h,

        source_file
    from source

),

plausible as (

    select
        * replace (
            -- Grobe physikalische Grenzen, bewusst weit gefasst: Sie sollen nur
            -- unmögliche Werte abfangen. In den eingefrorenen Daten liegen alle
            -- gültigen 2-m-Werte zwischen -82.5 °C (SPO) und +25.0 °C (SUM),
            -- es wird also nichts entfernt. Der Einzelwert +25.0 °C in Summit
            -- (5.6.2014, 19 UTC) ist dort unplausibel, liegt aber innerhalb der
            -- Grenzen; Wirkung auf das Jahresmittel 2014 rund +0.005 °C
            -- (siehe docs/resultate_ln2.md, Limitationen).
            case when temp_2m_c  between -90 and 30 then temp_2m_c  end as temp_2m_c,
            case when temp_10m_c between -90 and 30 then temp_10m_c end as temp_10m_c,
            case when temp_top_c between -90 and 30 then temp_top_c end as temp_top_c,
            case when rel_humidity_pct between 0 and 100 then rel_humidity_pct end as rel_humidity_pct,
            case when wind_dir_deg between 0 and 360 then wind_dir_deg end as wind_dir_deg
        )
    from typed

),

deduplicated as (

    select *
    from plausible
    qualify row_number() over (partition by site_code, observed_at_utc order by source_file) = 1

)

select * from deduplicated
